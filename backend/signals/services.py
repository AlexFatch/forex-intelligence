from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from instruments.models import Instrument
from .models import Signal, SignalEvent, SignalReview, SignalRevision, TakeProfitTarget


ACTIVE_STATUSES = (
    Signal.Status.DRAFT,
    Signal.Status.CANDIDATE,
    Signal.Status.PENDING_REVIEW,
    Signal.Status.APPROVED,
    Signal.Status.PUBLISHED,
)


def _require_permission(actor, codename: str) -> None:
    if not actor or not actor.is_authenticated or not actor.has_perm(f"signals.{codename}"):
        raise PermissionDenied(f"Permission required: signals.{codename}")


def _decimal_places_match(value: Decimal, precision: int) -> bool:
    try:
        return value == value.quantize(Decimal(1).scaleb(-precision))
    except InvalidOperation:
        return False


def validate_signal_terms(*, instrument, direction, signal_type, entry_price, entry_range_min,
                          entry_range_max, stop_loss, expires_at, take_profit_targets,
                          require_active: bool = True) -> None:
    errors: dict[str, str] = {}
    if not isinstance(instrument, Instrument):
        errors["instrument"] = "Select a valid instrument."
    elif require_active and not instrument.is_active:
        errors["instrument"] = "New signals require an active instrument."
    if direction not in SignalRevision.Direction.values:
        errors["direction"] = "Select BUY or SELL."
    if signal_type not in SignalRevision.SignalType.values:
        errors["signal_type"] = "Select market or pending."
    if not isinstance(expires_at, datetime) or timezone.is_naive(expires_at):
        errors["expires_at"] = "Expiry must be a timezone-aware datetime."
    elif expires_at <= timezone.now():
        errors["expires_at"] = "Expiry must be in the future."

    price_values = {
        "entry_price": entry_price,
        "stop_loss": stop_loss,
    }
    if entry_range_min is not None:
        price_values["entry_range_min"] = entry_range_min
    if entry_range_max is not None:
        price_values["entry_range_max"] = entry_range_max
    if not isinstance(take_profit_targets, (list, tuple)) or not take_profit_targets:
        errors["take_profit_targets"] = "At least one take-profit target is required."
        take_profit_targets = []
    for index, price in enumerate(take_profit_targets):
        price_values[f"take_profit_targets[{index}]"] = price
    for field, price in price_values.items():
        if not isinstance(price, Decimal):
            errors[field] = "Prices must be Decimal values; floating-point values are not accepted."
        elif price <= 0:
            errors[field] = "Price must be greater than zero."
        elif isinstance(instrument, Instrument):
            precision = instrument.price_precision
            if precision is None:
                errors["instrument"] = "Instrument precision must be configured."
            elif not _decimal_places_match(price, precision):
                errors[field] = f"Price exceeds the instrument precision of {precision} decimal places."

    if (entry_range_min is None) != (entry_range_max is None):
        errors["entry_range_min"] = "Provide both entry range bounds or neither."
    if isinstance(entry_range_min, Decimal) and isinstance(entry_range_max, Decimal):
        if entry_range_min > entry_range_max:
            errors["entry_range_min"] = "Entry range minimum must not exceed its maximum."
        if isinstance(entry_price, Decimal) and not entry_range_min <= entry_price <= entry_range_max:
            errors["entry_price"] = "Entry price must lie inside the entry range."

    lower_entry = entry_range_min if entry_range_min is not None else entry_price
    upper_entry = entry_range_max if entry_range_max is not None else entry_price
    if isinstance(stop_loss, Decimal) and isinstance(lower_entry, Decimal) and isinstance(upper_entry, Decimal):
        if direction == SignalRevision.Direction.BUY and stop_loss >= lower_entry:
            errors["stop_loss"] = "A BUY stop loss must be below the entry price or range."
        elif direction == SignalRevision.Direction.SELL and stop_loss <= upper_entry:
            errors["stop_loss"] = "A SELL stop loss must be above the entry price or range."

    if isinstance(take_profit_targets, (list, tuple)) and take_profit_targets:
        if all(isinstance(value, Decimal) for value in take_profit_targets):
            if len(set(take_profit_targets)) != len(take_profit_targets):
                errors["take_profit_targets"] = "Take-profit target prices must be unique."
        for index, target in enumerate(take_profit_targets):
            if not isinstance(target, Decimal) or not isinstance(lower_entry, Decimal) or not isinstance(upper_entry, Decimal):
                continue
            if direction == SignalRevision.Direction.BUY and target <= upper_entry:
                errors[f"take_profit_targets[{index}]"] = "BUY targets must be above the entry price or range."
            elif direction == SignalRevision.Direction.SELL and target >= lower_entry:
                errors[f"take_profit_targets[{index}]"] = "SELL targets must be below the entry price or range."
        for previous, current in zip(take_profit_targets, take_profit_targets[1:]):
            if isinstance(previous, Decimal) and isinstance(current, Decimal):
                if direction == SignalRevision.Direction.BUY and current <= previous:
                    errors["take_profit_targets"] = "BUY targets must be ordered from nearest to farthest (ascending)."
                elif direction == SignalRevision.Direction.SELL and current >= previous:
                    errors["take_profit_targets"] = "SELL targets must be ordered from nearest to farthest (descending)."

    if errors:
        raise ValidationError(errors)


class SignalService:
    @staticmethod
    def _initial_status(origin: str) -> str:
        if origin == Signal.Origin.HUMAN:
            return Signal.Status.DRAFT
        if origin in (Signal.Origin.AI, Signal.Origin.HYBRID):
            return Signal.Status.CANDIDATE
        raise ValidationError({"origin": "Select human, AI, or hybrid."})

    @staticmethod
    def _write_revision(*, signal, actor, revision_number: int, terms: dict) -> SignalRevision:
        revision = SignalRevision(
            signal=signal,
            revision_number=revision_number,
            instrument=terms["instrument"],
            direction=terms["direction"],
            signal_type=terms["signal_type"],
            entry_price=terms["entry_price"],
            entry_range_min=terms.get("entry_range_min"),
            entry_range_max=terms.get("entry_range_max"),
            stop_loss=terms["stop_loss"],
            expires_at=terms["expires_at"],
            authored_by=actor,
        )
        try:
            revision.full_clean()
            revision.save()
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        for position, price in enumerate(terms["take_profit_targets"], start=1):
            TakeProfitTarget.objects.create(revision=revision, position=position, price=price)
        return revision

    @staticmethod
    def _event(*, signal, revision, event_type, from_status, to_status, actor=None, reason="", metadata=None):
        SignalEvent.objects.create(
            signal=signal,
            revision=revision,
            event_type=event_type,
            from_status=from_status or "",
            to_status=to_status,
            actor=actor,
            reason=reason,
            metadata=metadata or {},
        )

    @classmethod
    def _expire_if_due(cls, signal, *, as_of=None) -> bool:
        as_of = as_of or timezone.now()
        if (signal.status in ACTIVE_STATUSES and signal.current_revision
                and signal.current_revision.expires_at <= as_of):
            cls._transition(signal, Signal.Status.EXPIRED, SignalEvent.EventType.EXPIRED, actor=None)
            return True
        return False

    @classmethod
    @transaction.atomic
    def create_signal(cls, *, actor, origin: str, **terms) -> Signal:
        _require_permission(actor, "add_signal")
        validate_signal_terms(**terms)
        status = cls._initial_status(origin)
        signal = Signal.objects.create(origin=origin, status=status, created_by=actor)
        revision = cls._write_revision(signal=signal, actor=actor, revision_number=1, terms=terms)
        signal.current_revision = revision
        signal.save(update_fields=("current_revision", "updated_at"))
        cls._event(signal=signal, revision=revision, event_type=SignalEvent.EventType.CREATED,
                   from_status="", to_status=status, actor=actor,
                   metadata={"origin": origin, "revision_number": revision.revision_number})
        return signal

    @classmethod
    @transaction.atomic
    def revise_signal(cls, *, actor, signal_id: int, **terms) -> Signal:
        _require_permission(actor, "revise_signal")
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        if signal.status not in ACTIVE_STATUSES:
            raise ValidationError({"status": f"Signals in {signal.status} status cannot be revised."})
        validate_signal_terms(**terms)
        previous_status = signal.status
        previous = signal.current_revision
        number = signal.revisions.order_by("-revision_number").values_list("revision_number", flat=True).first() + 1
        revision = cls._write_revision(signal=signal, actor=actor, revision_number=number, terms=terms)
        signal.current_revision = revision
        signal.approved_revision = None
        signal.status = cls._initial_status(signal.origin)
        signal.save(update_fields=("current_revision", "approved_revision", "status", "updated_at"))
        cls._event(signal=signal, revision=revision, event_type=SignalEvent.EventType.REVISION_CREATED,
                   from_status=previous_status, to_status=signal.status, actor=actor,
                   metadata={"previous_revision": previous.revision_number, "revision_number": number,
                             "previous_revision_was_published": previous_status == Signal.Status.PUBLISHED})
        return signal

    @classmethod
    @transaction.atomic
    def submit_for_review(cls, *, actor, signal_id: int) -> Signal:
        _require_permission(actor, "submit_signal")
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        if signal.status not in (Signal.Status.DRAFT, Signal.Status.CANDIDATE):
            raise ValidationError({"status": "Only a draft or candidate can be submitted for review."})
        cls._transition(signal, Signal.Status.PENDING_REVIEW, SignalEvent.EventType.SUBMITTED, actor)
        return signal

    @classmethod
    @transaction.atomic
    def approve(cls, *, actor, signal_id: int, reason: str = "") -> Signal:
        _require_permission(actor, "review_signal")
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        cls._require_reviewable(signal, actor)
        SignalReview.objects.create(signal=signal, revision=signal.current_revision, reviewer=actor,
                                    decision=SignalReview.Decision.APPROVED, reason=reason)
        signal.approved_revision = signal.current_revision
        cls._transition(signal, Signal.Status.APPROVED, SignalEvent.EventType.APPROVED, actor, reason=reason,
                        update_fields=("status", "approved_revision", "updated_at"))
        return signal

    @classmethod
    @transaction.atomic
    def reject(cls, *, actor, signal_id: int, reason: str) -> Signal:
        _require_permission(actor, "review_signal")
        reason = reason.strip()
        if not reason:
            raise ValidationError({"reason": "A rejection reason is required."})
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        cls._require_reviewable(signal, actor)
        SignalReview.objects.create(signal=signal, revision=signal.current_revision, reviewer=actor,
                                    decision=SignalReview.Decision.REJECTED, reason=reason)
        cls._transition(signal, Signal.Status.REJECTED, SignalEvent.EventType.REJECTED, actor, reason=reason)
        return signal

    @staticmethod
    def _require_reviewable(signal: Signal, actor) -> None:
        if signal.status != Signal.Status.PENDING_REVIEW:
            raise ValidationError({"status": "Only a signal awaiting review can be approved or rejected."})
        if signal.current_revision.authored_by_id == actor.pk:
            raise PermissionDenied("A signal author cannot review their own revision.")

    @classmethod
    @transaction.atomic
    def publish(cls, *, actor, signal_id: int) -> Signal:
        _require_permission(actor, "publish_signal")
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        if signal.status != Signal.Status.APPROVED or signal.approved_revision_id != signal.current_revision_id:
            raise ValidationError({"status": "Only the currently approved revision can be published."})
        cls._transition(signal, Signal.Status.PUBLISHED, SignalEvent.EventType.PUBLISHED, actor)
        return signal

    @classmethod
    @transaction.atomic
    def cancel(cls, *, actor, signal_id: int, reason: str) -> Signal:
        _require_permission(actor, "cancel_signal")
        reason = reason.strip()
        if not reason:
            raise ValidationError({"reason": "A cancellation reason is required."})
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if cls._expire_if_due(signal):
            return signal
        if signal.status not in ACTIVE_STATUSES:
            raise ValidationError({"status": f"Signals in {signal.status} status cannot be cancelled."})
        cls._transition(signal, Signal.Status.CANCELLED, SignalEvent.EventType.CANCELLED, actor, reason=reason)
        return signal

    @classmethod
    @transaction.atomic
    def expire(cls, *, signal_id: int, as_of=None) -> Signal:
        as_of = as_of or timezone.now()
        signal = Signal.objects.select_for_update(of=("self",)).select_related("current_revision").get(pk=signal_id)
        if signal.status not in ACTIVE_STATUSES:
            raise ValidationError({"status": f"Signals in {signal.status} status cannot expire."})
        if signal.current_revision.expires_at > as_of:
            raise ValidationError({"expires_at": "Signal expiry time has not been reached."})
        cls._transition(signal, Signal.Status.EXPIRED, SignalEvent.EventType.EXPIRED, actor=None)
        return signal

    @classmethod
    def expire_due(cls, *, as_of=None) -> int:
        as_of = as_of or timezone.now()
        signal_ids = Signal.objects.filter(status__in=ACTIVE_STATUSES,
                                           current_revision__expires_at__lte=as_of).values_list("pk", flat=True)
        expired = 0
        for signal_id in signal_ids.iterator():
            try:
                cls.expire(signal_id=signal_id, as_of=as_of)
            except ValidationError:
                # A concurrent transition may have made this signal terminal.
                continue
            expired += 1
        return expired

    @classmethod
    def _transition(cls, signal, to_status, event_type, actor, *, reason="", update_fields=("status", "updated_at")):
        from_status = signal.status
        signal.status = to_status
        signal.save(update_fields=update_fields)
        cls._event(signal=signal, revision=signal.current_revision, event_type=event_type,
                   from_status=from_status, to_status=to_status, actor=actor, reason=reason)
