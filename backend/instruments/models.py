import re
from decimal import Decimal

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models.functions import Lower


class InstrumentCategory(models.Model):
    """Extensible category metadata; categories are managed by administrators."""

    slug = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=80)
    requires_currency_pair = models.BooleanField(default=False)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "instrument categories"

    def __str__(self) -> str:
        return self.name


class Instrument(models.Model):
    symbol = models.CharField(max_length=32, validators=[RegexValidator(r"^[A-Za-z0-9._/-]+$", "Use letters, digits, dot, underscore, slash, or hyphen.")])
    display_name = models.CharField(max_length=120)
    category = models.ForeignKey(InstrumentCategory, on_delete=models.PROTECT, related_name="instruments")
    base_currency = models.CharField(max_length=3, blank=True, default="")
    quote_currency = models.CharField(max_length=3, blank=True, default="")
    pip_size = models.DecimalField(max_digits=20, decimal_places=12, validators=[MinValueValidator(Decimal("0.000000000001"))])
    price_precision = models.PositiveSmallIntegerField(validators=[MaxValueValidator(12)])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("symbol",)
        constraints = [
            models.UniqueConstraint(Lower("symbol"), name="instrument_symbol_ci_uniq"),
            models.CheckConstraint(condition=models.Q(pip_size__gt=0), name="instrument_pip_positive"),
            models.CheckConstraint(condition=models.Q(price_precision__lte=12), name="instrument_precision_max_12"),
        ]

    def clean(self) -> None:
        super().clean()
        self.symbol = (self.symbol or "").strip().upper()
        self.display_name = (self.display_name or "").strip()
        self.base_currency = (self.base_currency or "").strip().upper()
        self.quote_currency = (self.quote_currency or "").strip().upper()
        errors: dict[str, str] = {}
        if not self.display_name:
            errors["display_name"] = "A display name is required."
        if self.price_precision is not None and isinstance(self.pip_size, Decimal):
            pip_places = max(0, -self.pip_size.normalize().as_tuple().exponent)
            if pip_places > self.price_precision:
                errors["pip_size"] = "Pip size cannot require more decimal places than the instrument precision."
        try:
            category = self.category if self.category_id else None
        except InstrumentCategory.DoesNotExist:
            category = None
            errors["category"] = "Select a valid instrument category."
        if category and category.requires_currency_pair:
            if not self.base_currency or not self.quote_currency:
                errors["base_currency"] = "Forex instruments require base and quote currencies."
            if self.base_currency and not re.fullmatch(r"[A-Z]{3}", self.base_currency):
                errors["base_currency"] = "Currency codes must contain exactly three letters."
            if self.quote_currency and not re.fullmatch(r"[A-Z]{3}", self.quote_currency):
                errors["quote_currency"] = "Currency codes must contain exactly three letters."
            if self.base_currency and self.quote_currency and self.base_currency == self.quote_currency:
                errors["quote_currency"] = "Base and quote currencies must differ."
            if self.base_currency and self.quote_currency and self.symbol != f"{self.base_currency}{self.quote_currency}":
                errors["symbol"] = "Forex pair symbols must be the base and quote codes concatenated (for example EURUSD)."
        elif self.base_currency or self.quote_currency:
            errors["base_currency"] = "Only currency-pair categories may set base and quote currencies."
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(
                "symbol", "category_id", "base_currency", "quote_currency", "pip_size", "price_precision"
            ).first()
            if original:
                current = {
                    "symbol": self.symbol,
                    "category_id": self.category_id,
                    "base_currency": self.base_currency,
                    "quote_currency": self.quote_currency,
                    "pip_size": self.pip_size,
                    "price_precision": self.price_precision,
                }
                if original != current:
                    SignalRevision = apps.get_model("signals", "SignalRevision")
                    if SignalRevision.objects.filter(instrument_id=self.pk).exists():
                        errors["instrument"] = (
                            "Core instrument identity and price precision cannot change after signals reference it. "
                            "Create a new instrument and deactivate the old one."
                        )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.symbol} — {self.display_name}"
