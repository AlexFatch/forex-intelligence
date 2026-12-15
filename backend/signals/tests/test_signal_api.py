from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from instruments.models import Instrument, InstrumentCategory
from signals.models import Signal


@override_settings(REST_FRAMEWORK={
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
})
class SignalApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        category = InstrumentCategory.objects.get(slug="forex")
        cls.instrument = Instrument.objects.create(
            symbol="EURUSD", display_name="Euro / US Dollar", category=category,
            base_currency="EUR", quote_currency="USD", pip_size=Decimal("0.0001"), price_precision=5,
        )
        User = get_user_model()
        cls.author = User.objects.create_user(username="api-author", password="test-password")
        cls.reviewer = User.objects.create_user(username="api-reviewer", password="test-password")
        cls.publisher = User.objects.create_user(username="api-publisher", password="test-password")
        cls.reader = User.objects.create_user(username="api-reader", password="test-password")
        cls.grant(cls.author, "add_signal", "submit_signal", "revise_signal", "cancel_signal", "view_signal")
        cls.grant(cls.reviewer, "review_signal", "view_signal")
        cls.grant(cls.publisher, "publish_signal", "view_signal")
        cls.grant(cls.reader, "view_signal")

    @classmethod
    def grant(cls, user, *codenames):
        user.user_permissions.add(*[
            Permission.objects.get(content_type__app_label="signals", codename=codename)
            for codename in codenames
        ])
        user.refresh_from_db()

    def payload(self, **overrides):
        values = {
            "instrument": self.instrument.pk,
            "origin": "human",
            "direction": "buy",
            "signal_type": "market",
            "entry_price": "1.10000",
            "stop_loss": "1.09500",
            "expires_at": (timezone.now() + timedelta(days=1)).isoformat(),
            "take_profit_targets": ["1.10500", "1.11000"],
        }
        values.update(overrides)
        return values

    def create_signal(self, **overrides):
        self.client.force_authenticate(self.author)
        response = self.client.post("/api/v1/signals/", self.payload(**overrides), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def test_authentication_and_role_permissions(self):
        self.assertEqual(self.client.get("/api/v1/signals/").status_code, 401)
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.post("/api/v1/signals/", self.payload(), format="json").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/signals/").status_code, 200)

    def test_jwt_token_authentication_remains_available(self):
        response = self.client.post("/api/v1/auth/token/", {"username": self.reader.username, "password": "test-password"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        self.assertEqual(self.client.get("/api/v1/signals/").status_code, 200)

    def test_create_ai_candidate_submit_approve_and_publish(self):
        signal_id = self.create_signal(origin="ai")
        detail = self.client.get(f"/api/v1/signals/{signal_id}/")
        self.assertEqual(detail.status_code, 200, detail.data)
        self.assertEqual(detail.data["status"], Signal.Status.CANDIDATE)
        self.assertEqual(detail.data["origin"], Signal.Origin.AI)

        self.client.force_authenticate(self.publisher)
        denied = self.client.post(f"/api/v1/signals/{signal_id}/publish/", {}, format="json")
        self.assertEqual(denied.status_code, 400)

        self.client.force_authenticate(self.author)
        forbidden_review = self.client.post(f"/api/v1/signals/{signal_id}/approve/", {}, format="json")
        self.assertEqual(forbidden_review.status_code, 403)
        submitted = self.client.post(f"/api/v1/signals/{signal_id}/submit/", {}, format="json")
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(submitted.data["status"], Signal.Status.PENDING_REVIEW)

        self.client.force_authenticate(self.reviewer)
        approved = self.client.post(f"/api/v1/signals/{signal_id}/approve/", {"reason": "Checked manually."}, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(approved.data["status"], Signal.Status.APPROVED)

        self.client.force_authenticate(self.publisher)
        published = self.client.post(f"/api/v1/signals/{signal_id}/publish/", {}, format="json")
        self.assertEqual(published.status_code, 200, published.data)
        self.assertEqual(published.data["status"], Signal.Status.PUBLISHED)
        self.assertEqual(published.data["current_revision"]["take_profit_targets"], [
            {"position": 1, "price": "1.105"}, {"position": 2, "price": "1.11"},
        ])

    def test_create_reject_and_cancel_workflow(self):
        signal_id = self.create_signal()
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.post(f"/api/v1/signals/{signal_id}/submit/", {}, format="json").status_code, 200)
        self.client.force_authenticate(self.reviewer)
        rejected = self.client.post(f"/api/v1/signals/{signal_id}/reject/", {"reason": "Not enough evidence."}, format="json")
        self.assertEqual(rejected.status_code, 200, rejected.data)
        self.assertEqual(rejected.data["status"], Signal.Status.REJECTED)
        reviews = self.client.get(f"/api/v1/signals/{signal_id}/reviews/")
        self.assertEqual(reviews.status_code, 200)
        self.assertEqual(len(reviews.data["results"]), 1)

        another = self.create_signal()
        self.client.force_authenticate(self.author)
        cancelled = self.client.post(f"/api/v1/signals/{another}/cancel/", {"reason": "Setup withdrawn."}, format="json")
        self.assertEqual(cancelled.status_code, 200, cancelled.data)
        self.assertEqual(cancelled.data["status"], Signal.Status.CANCELLED)

    def test_signal_filters_and_revision_event_history(self):
        signal_id = self.create_signal(origin="hybrid")
        self.client.force_authenticate(self.author)
        revision_terms = self.payload()
        revision_terms.pop("origin")
        revised = self.client.post(f"/api/v1/signals/{signal_id}/revisions/", revision_terms, format="json")
        self.assertEqual(revised.status_code, 200, revised.data)
        self.assertEqual(revised.data["current_revision"]["revision_number"], 2)
        # Origin is a stable attribute of the logical signal; revision request input must not change it.
        self.assertEqual(revised.data["origin"], Signal.Origin.HYBRID)
        revisions = self.client.get(f"/api/v1/signals/{signal_id}/revisions/")
        events = self.client.get(f"/api/v1/signals/{signal_id}/events/")
        self.assertEqual(revisions.status_code, 200)
        self.assertEqual(len(revisions.data["results"]), 2)
        self.assertEqual(events.status_code, 200)
        self.assertEqual(len(events.data["results"]), 2)
        filtered = self.client.get("/api/v1/signals/?instrument=EURUSD&direction=buy&origin=hybrid&status=candidate")
        self.assertEqual(len(filtered.data["results"]), 1)
        self.assertEqual(self.client.get("/api/v1/signals/?status=unknown").status_code, 400)

    def test_api_validates_terms_before_creation(self):
        response = self.client.post("/api/v1/signals/", self.payload(stop_loss="1.10100"), format="json")
        self.assertEqual(response.status_code, 401)
        self.client.force_authenticate(self.author)
        response = self.client.post("/api/v1/signals/", self.payload(stop_loss="1.10100"), format="json")
        self.assertEqual(response.status_code, 400)
