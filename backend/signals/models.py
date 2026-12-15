from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from instruments.models import Instrument


class ImmutableQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise TypeError(f"{self.model.__name__} records are append-only.")

    def delete(self):
        raise TypeError(f"{self.model.__name__} records are append-only.")


class ImmutableModel(models.Model):
    objects = ImmutableQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError(f"{type(self).__name__} records are immutable; create a new record instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(f"{type(self).__name__} records are immutable.")


class Signal(models.Model):
    class Origin(models.TextChoices):
        HUMAN = "human", "Human"
        AI = "ai", "AI"
        HYBRID = "hybrid", "Hybrid"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        CANDIDATE = "candidate", "AI or hybrid candidate"
        PENDING_REVIEW = "pending_review", "Awaiting review"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    id = models.BigAutoField(primary_key=True)
    origin = models.CharField(max_length=12, choices=Origin.choices)
    status = models.CharField(max_length=20, choices=Status.choices)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_trading_signals")
    current_revision = models.ForeignKey("SignalRevision", null=True, blank=True, on_delete=models.PROTECT, related_name="current_for_signals")
    approved_revision = models.ForeignKey("SignalRevision", null=True, blank=True, on_delete=models.PROTECT, related_name="approved_for_signals")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        permissions = [
            ("submit_signal", "Can submit signals for review"),
            ("review_signal", "Can approve or reject signals"),
            ("publish_signal", "Can publish approved signals"),
            ("cancel_signal", "Can cancel signals"),
            ("revise_signal", "Can create signal revisions"),
        ]


class SignalRevision(ImmutableModel):
    class Direction(models.TextChoices):
        BUY = "buy", "Buy"
        SELL = "sell", "Sell"

    class SignalType(models.TextChoices):
        MARKET = "market", "Market"
        PENDING = "pending", "Pending"

    signal = models.ForeignKey(Signal, on_delete=models.PROTECT, related_name="revisions")
    revision_number = models.PositiveIntegerField()
    instrument = models.ForeignKey(Instrument, on_delete=models.PROTECT, related_name="signal_revisions")
    direction = models.CharField(max_length=4, choices=Direction.choices)
    signal_type = models.CharField(max_length=8, choices=SignalType.choices)
    entry_price = models.DecimalField(max_digits=24, decimal_places=12)
    entry_range_min = models.DecimalField(max_digits=24, decimal_places=12, null=True, blank=True)
    entry_range_max = models.DecimalField(max_digits=24, decimal_places=12, null=True, blank=True)
    stop_loss = models.DecimalField(max_digits=24, decimal_places=12)
    expires_at = models.DateTimeField()
    authored_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="authored_signal_revisions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("revision_number",)
        constraints = [
            models.UniqueConstraint(fields=("signal", "revision_number"), name="signal_revision_number_uniq"),
            models.CheckConstraint(condition=Q(entry_price__gt=0), name="signal_revision_entry_positive"),
            models.CheckConstraint(condition=Q(stop_loss__gt=0), name="signal_revision_stop_positive"),
            models.CheckConstraint(
                condition=(Q(entry_range_min__isnull=True, entry_range_max__isnull=True) | Q(entry_range_min__isnull=False, entry_range_max__isnull=False, entry_range_min__lte=F("entry_range_max"))),
                name="signal_revision_entry_range_valid",
            ),
        ]


class TakeProfitTarget(ImmutableModel):
    revision = models.ForeignKey(SignalRevision, on_delete=models.PROTECT, related_name="targets")
    position = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=24, decimal_places=12)

    class Meta:
        ordering = ("position",)
        constraints = [
            models.UniqueConstraint(fields=("revision", "position"), name="signal_target_position_uniq"),
            models.CheckConstraint(condition=Q(position__gte=1), name="signal_target_position_positive"),
            models.CheckConstraint(condition=Q(price__gt=0), name="signal_target_price_positive"),
        ]


class SignalReview(ImmutableModel):
    class Decision(models.TextChoices):
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    signal = models.ForeignKey(Signal, on_delete=models.PROTECT, related_name="reviews")
    revision = models.ForeignKey(SignalRevision, on_delete=models.PROTECT, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="signal_reviews")
    decision = models.CharField(max_length=8, choices=Decision.choices)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")


class SignalEvent(ImmutableModel):
    class EventType(models.TextChoices):
        CREATED = "created", "Created"
        SUBMITTED = "submitted", "Submitted for review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"
        REVISION_CREATED = "revision_created", "Revision created"

    signal = models.ForeignKey(Signal, on_delete=models.PROTECT, related_name="events")
    revision = models.ForeignKey(SignalRevision, on_delete=models.PROTECT, related_name="events")
    event_type = models.CharField(max_length=20, choices=EventType.choices)
    from_status = models.CharField(max_length=20, choices=Signal.Status.choices, blank=True, default="")
    to_status = models.CharField(max_length=20, choices=Signal.Status.choices)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="signal_events")
    reason = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")
