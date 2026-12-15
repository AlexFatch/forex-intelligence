from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from instruments.models import Instrument, InstrumentCategory
from signals.models import Signal, SignalEvent, SignalReview, SignalRevision, TakeProfitTarget
from signals.services import SignalService
from instruments.services import InstrumentService


class SignalServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = InstrumentCategory.objects.get(slug="forex")
        cls.instrument = Instrument.objects.create(
            symbol="EURUSD", display_name="Euro / US Dollar", category=cls.category,
            base_currency="EUR", quote_currency="USD", pip_size=Decimal("0.0001"), price_precision=5,
        )
        User = get_user_model()
        cls.author = User.objects.create_user(username="author", password="test-password")
        cls.reviewer = User.objects.create_user(username="reviewer", password="test-password")
        cls.publisher = User.objects.create_user(username="publisher", password="test-password")
        cls.author.user_permissions.add(*[
            Permission.objects.get(content_type__app_label="signals", codename=name)
            for name in ("add_signal", "submit_signal", "revise_signal", "cancel_signal", "view_signal")
        ])
        cls.reviewer.user_permissions.add(Permission.objects.get(content_type__app_label="signals", codename="review_signal"))
        cls.publisher.user_permissions.add(Permission.objects.get(content_type__app_label="signals", codename="publish_signal"))
        cls.instrument_manager = User.objects.create_user(username="instrument-manager", password="test-password")
        cls.instrument_manager.user_permissions.add(Permission.objects.get(content_type__app_label="instruments", codename="change_instrument"))

    def terms(self, **overrides):
        values = {
            "instrument": self.instrument,
            "direction": SignalRevision.Direction.BUY,
            "signal_type": SignalRevision.SignalType.MARKET,
            "entry_price": Decimal("1.10000"),
            "entry_range_min": None,
            "entry_range_max": None,
            "stop_loss": Decimal("1.09500"),
            "expires_at": timezone.now() + timedelta(days=1),
            "take_profit_targets": [Decimal("1.10500"), Decimal("1.11000")],
        }
        values.update(overrides)
        return values

    def create(self, origin=Signal.Origin.HUMAN, **overrides):
        return SignalService.create_signal(actor=self.author, origin=origin, **self.terms(**overrides))

    def test_buy_market_signal_and_multiple_targets(self):
        signal = self.create()
        revision = signal.current_revision
        self.assertEqual(signal.status, Signal.Status.DRAFT)
        self.assertEqual(revision.direction, SignalRevision.Direction.BUY)
        self.assertEqual(list(revision.targets.values_list("price", flat=True)), [Decimal("1.10500"), Decimal("1.11000")])
        self.assertEqual(revision.signal_type, SignalRevision.SignalType.MARKET)

    def test_sell_pending_signal_targets_descend(self):
        signal = self.create(direction=SignalRevision.Direction.SELL,
                             signal_type=SignalRevision.SignalType.PENDING,
                             entry_price=Decimal("1.10000"), stop_loss=Decimal("1.10500"),
                             take_profit_targets=[Decimal("1.09500"), Decimal("1.09000")])
        self.assertEqual(signal.current_revision.direction, SignalRevision.Direction.SELL)
        self.assertEqual(signal.current_revision.signal_type, SignalRevision.SignalType.PENDING)

    def test_ai_and_hybrid_origins_start_as_candidates(self):
        self.assertEqual(self.create(origin=Signal.Origin.AI).status, Signal.Status.CANDIDATE)
        self.assertEqual(self.create(origin=Signal.Origin.HYBRID).status, Signal.Status.CANDIDATE)

    def test_rejects_buy_stop_loss_at_or_above_entry(self):
        with self.assertRaises(ValidationError):
            self.create(stop_loss=Decimal("1.10000"))

    def test_rejects_sell_stop_loss_at_or_below_entry(self):
        with self.assertRaises(ValidationError):
            self.create(direction=SignalRevision.Direction.SELL, stop_loss=Decimal("1.10000"),
                        take_profit_targets=[Decimal("1.09500")])

    def test_rejects_target_on_wrong_side(self):
        with self.assertRaises(ValidationError):
            self.create(take_profit_targets=[Decimal("1.09900")])

    def test_rejects_targets_not_ordered_nearest_first(self):
        with self.assertRaises(ValidationError):
            self.create(take_profit_targets=[Decimal("1.11000"), Decimal("1.10500")])

    def test_rejects_duplicate_targets(self):
        with self.assertRaises(ValidationError):
            self.create(take_profit_targets=[Decimal("1.10500"), Decimal("1.10500")])

    def test_rejects_partial_or_reversed_entry_range(self):
        with self.assertRaises(ValidationError):
            self.create(entry_range_min=Decimal("1.09900"))
        with self.assertRaises(ValidationError):
            self.create(entry_range_min=Decimal("1.10100"), entry_range_max=Decimal("1.09900"))

    def test_entry_range_must_contain_entry_and_stop_and_targets_must_clear_range(self):
        with self.assertRaises(ValidationError):
            self.create(entry_range_min=Decimal("1.10100"), entry_range_max=Decimal("1.10200"))
        with self.assertRaises(ValidationError):
            self.create(entry_range_min=Decimal("1.09900"), entry_range_max=Decimal("1.10100"),
                        stop_loss=Decimal("1.10000"))
        with self.assertRaises(ValidationError):
            self.create(entry_range_min=Decimal("1.09900"), entry_range_max=Decimal("1.10100"),
                        take_profit_targets=[Decimal("1.10000")])

    def test_rejects_precision_overflow_and_float_prices(self):
        with self.assertRaises(ValidationError):
            self.create(entry_price=Decimal("1.100001"))
        with self.assertRaises(ValidationError):
            self.create(entry_price=1.1)

    def test_rejects_missing_targets_and_invalid_instrument_at_service_boundary(self):
        with self.assertRaises(ValidationError):
            self.create(take_profit_targets=[])
        invalid_terms = self.terms(instrument=None)
        with self.assertRaises(ValidationError):
            SignalService.create_signal(actor=self.author, origin=Signal.Origin.HUMAN, **invalid_terms)

    def test_requires_future_expiry_and_active_instrument(self):
        with self.assertRaises(ValidationError):
            self.create(expires_at=timezone.now() - timedelta(seconds=1))
        self.instrument.is_active = False
        self.instrument.save()
        with self.assertRaises(ValidationError):
            self.create()

    def test_ai_candidate_cannot_be_approved_or_published_without_review(self):
        signal = self.create(origin=Signal.Origin.AI)
        with self.assertRaises(ValidationError):
            SignalService.approve(actor=self.reviewer, signal_id=signal.pk)
        with self.assertRaises(ValidationError):
            SignalService.publish(actor=self.publisher, signal_id=signal.pk)
        self.assertEqual(signal.status, Signal.Status.CANDIDATE)

    def test_complete_approval_publication_workflow_is_audited(self):
        signal = self.create(origin=Signal.Origin.AI)
        SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        with self.assertRaises(PermissionDenied):
            SignalService.approve(actor=self.author, signal_id=signal.pk)
        SignalService.approve(actor=self.reviewer, signal_id=signal.pk, reason="Reviewed by human.")
        SignalService.publish(actor=self.publisher, signal_id=signal.pk)
        signal.refresh_from_db()
        self.assertEqual(signal.status, Signal.Status.PUBLISHED)
        self.assertEqual(list(signal.events.values_list("event_type", flat=True)), [
            "created", "submitted", "approved", "published",
        ])
        self.assertEqual(signal.reviews.count(), 1)
        self.assertEqual(signal.reviews.get().decision, SignalReview.Decision.APPROVED)

    def test_author_cannot_review_own_revision(self):
        self.author.user_permissions.add(Permission.objects.get(content_type__app_label="signals", codename="review_signal"))
        signal = self.create()
        SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        with self.assertRaises(PermissionDenied):
            SignalService.approve(actor=self.author, signal_id=signal.pk)

    def test_rejection_requires_a_reason_and_is_terminal(self):
        signal = self.create()
        SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        with self.assertRaises(ValidationError):
            SignalService.reject(actor=self.reviewer, signal_id=signal.pk, reason="  ")
        SignalService.reject(actor=self.reviewer, signal_id=signal.pk, reason="Invalid setup")
        signal.refresh_from_db()
        self.assertEqual(signal.status, Signal.Status.REJECTED)
        self.assertEqual(signal.reviews.get().reason, "Invalid setup")
        with self.assertRaises(ValidationError):
            SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)

    def test_cancellation_requires_reason_and_only_applies_to_live_status(self):
        signal = self.create()
        with self.assertRaises(ValidationError):
            SignalService.cancel(actor=self.author, signal_id=signal.pk, reason=" ")
        SignalService.cancel(actor=self.author, signal_id=signal.pk, reason="Market conditions changed")
        signal.refresh_from_db()
        self.assertEqual(signal.status, Signal.Status.CANCELLED)

    def test_expiry_transitions_due_live_signal_and_records_system_actor(self):
        expires_at = timezone.now() + timedelta(minutes=1)
        signal = self.create(expires_at=expires_at)
        with self.assertRaises(ValidationError):
            SignalService.expire(signal_id=signal.pk, as_of=expires_at - timedelta(seconds=1))
        self.assertEqual(SignalService.expire_due(as_of=expires_at + timedelta(seconds=1)), 1)
        signal.refresh_from_db()
        self.assertEqual(signal.status, Signal.Status.EXPIRED)
        event = signal.events.get(event_type=SignalEvent.EventType.EXPIRED)
        self.assertIsNone(event.actor)

    def test_lifecycle_actions_cannot_publish_or_advance_a_due_signal(self):
        expires_at = timezone.now() + timedelta(minutes=1)
        signal = self.create(expires_at=expires_at)
        with patch("signals.services.timezone.now", return_value=expires_at + timedelta(seconds=1)):
            result = SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        self.assertEqual(result.status, Signal.Status.EXPIRED)
        self.assertEqual(signal.events.filter(event_type=SignalEvent.EventType.EXPIRED).count(), 1)
        self.assertEqual(signal.events.filter(event_type=SignalEvent.EventType.SUBMITTED).count(), 0)

    def test_published_revision_and_its_targets_cannot_be_mutated(self):
        signal = self.create()
        SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        SignalService.approve(actor=self.reviewer, signal_id=signal.pk)
        SignalService.publish(actor=self.publisher, signal_id=signal.pk)
        revision = signal.current_revision
        original_price = revision.entry_price
        revision.entry_price = Decimal("1.10100")
        with self.assertRaises(DjangoValidationError):
            revision.save()
        with self.assertRaises(TypeError):
            SignalRevision.objects.filter(pk=revision.pk).update(entry_price=Decimal("1.10100"))
        target = revision.targets.first()
        with self.assertRaises(DjangoValidationError):
            target.delete()
        self.assertEqual(SignalRevision.objects.get(pk=revision.pk).entry_price, original_price)

    def test_correction_creates_new_revision_and_requires_new_approval(self):
        signal = self.create(origin=Signal.Origin.AI)
        SignalService.submit_for_review(actor=self.author, signal_id=signal.pk)
        SignalService.approve(actor=self.reviewer, signal_id=signal.pk)
        SignalService.publish(actor=self.publisher, signal_id=signal.pk)
        old_revision = signal.current_revision
        revised = SignalService.revise_signal(actor=self.author, signal_id=signal.pk,
                                              **self.terms(entry_price=Decimal("1.10100"),
                                                           stop_loss=Decimal("1.09600"),
                                                           take_profit_targets=[Decimal("1.10600")]))
        self.assertEqual(revised.current_revision.revision_number, 2)
        self.assertNotEqual(revised.current_revision_id, old_revision.pk)
        self.assertEqual(revised.status, Signal.Status.CANDIDATE)
        self.assertIsNone(revised.approved_revision_id)
        self.assertEqual(old_revision.entry_price, Decimal("1.10000"))

    def test_referenced_instrument_price_identity_cannot_be_changed(self):
        self.create()
        with self.assertRaises(ValidationError):
            InstrumentService.update_instrument(actor=self.instrument_manager, instrument=self.instrument,
                                                price_precision=4)

    def test_service_enforces_permissions(self):
        user = get_user_model().objects.create_user(username="no-signal-permission", password="test-password")
        with self.assertRaises(PermissionDenied):
            SignalService.create_signal(actor=user, origin=Signal.Origin.HUMAN, **self.terms())
