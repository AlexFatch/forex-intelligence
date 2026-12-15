from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import Instrument


def _require_permission(actor, codename: str) -> None:
    if not actor or not actor.is_authenticated or not actor.has_perm(f"instruments.{codename}"):
        raise PermissionDenied(f"Permission required: instruments.{codename}")


class InstrumentService:
    @staticmethod
    @transaction.atomic
    def create_instrument(*, actor, **attributes) -> Instrument:
        _require_permission(actor, "add_instrument")
        instrument = Instrument(**attributes)
        try:
            instrument.full_clean()
            instrument.save()
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        return instrument

    @staticmethod
    @transaction.atomic
    def update_instrument(*, actor, instrument: Instrument, **attributes) -> Instrument:
        _require_permission(actor, "change_instrument")
        for field, value in attributes.items():
            setattr(instrument, field, value)
        try:
            instrument.full_clean()
            instrument.save()
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        return instrument
