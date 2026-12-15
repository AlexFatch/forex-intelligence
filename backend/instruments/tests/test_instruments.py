from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework.exceptions import PermissionDenied

from instruments.models import Instrument, InstrumentCategory
from instruments.services import InstrumentService


class InstrumentModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.forex = InstrumentCategory.objects.get(slug="forex")

    def make_instrument(self, **overrides):
        values = {
            "symbol": "EURUSD",
            "display_name": "Euro / US Dollar",
            "category": self.forex,
            "base_currency": "EUR",
            "quote_currency": "USD",
            "pip_size": Decimal("0.0001"),
            "price_precision": 5,
        }
        values.update(overrides)
        return Instrument(**values)

    def test_valid_forex_pair_is_normalized_and_saved(self):
        instrument = self.make_instrument(symbol="eurusd", base_currency="eur", quote_currency="usd")
        instrument.save()
        self.assertEqual(instrument.symbol, "EURUSD")
        self.assertEqual(instrument.base_currency, "EUR")
        self.assertEqual(instrument.quote_currency, "USD")

    def test_rejects_mismatched_symbol(self):
        with self.assertRaises(DjangoValidationError):
            self.make_instrument(symbol="GBPUSD").full_clean()

    def test_rejects_same_currency_pair(self):
        with self.assertRaises(DjangoValidationError):
            self.make_instrument(quote_currency="EUR").full_clean()

    def test_rejects_pip_size_beyond_price_precision(self):
        with self.assertRaises(DjangoValidationError):
            self.make_instrument(pip_size=Decimal("0.000001"), price_precision=5).full_clean()

    def test_non_forex_categories_are_extensible(self):
        category = InstrumentCategory.objects.create(slug="index", name="Index", requires_currency_pair=False)
        instrument = self.make_instrument(symbol="US500", display_name="US 500", category=category,
                                          base_currency="", quote_currency="", pip_size=Decimal("0.1"),
                                          price_precision=1)
        instrument.save()
        self.assertEqual(instrument.category, category)


class InstrumentApiTests(APITestCase):
    def setUp(self):
        self.forex = InstrumentCategory.objects.get(slug="forex")
        self.user = get_user_model().objects.create_user(username="instrument-manager", password="test-password")

    def grant(self, *codenames):
        self.user.user_permissions.add(*[
            Permission.objects.get(content_type__app_label="instruments", codename=codename)
            for codename in codenames
        ])
        self.client.force_authenticate(self.user)

    def payload(self, **overrides):
        values = {
            "symbol": "EURUSD",
            "display_name": "Euro / US Dollar",
            "category": "forex",
            "base_currency": "EUR",
            "quote_currency": "USD",
            "pip_size": "0.0001",
            "price_precision": 5,
            "is_active": True,
        }
        values.update(overrides)
        return values

    def test_api_requires_authentication_and_permissions(self):
        self.assertEqual(self.client.get("/api/v1/instruments/").status_code, 401)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get("/api/v1/instruments/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/instruments/", self.payload(), format="json").status_code, 403)

    def test_instrument_create_list_filter_detail_and_deactivate(self):
        self.grant("add_instrument", "view_instrument", "change_instrument")
        response = self.client.post("/api/v1/instruments/", self.payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        instrument_id = response.data["id"]
        self.assertEqual(response.data["symbol"], "EURUSD")
        self.assertEqual(self.client.get("/api/v1/instruments/?active=true").status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/instruments/{instrument_id}/").status_code, 200)
        update = self.client.patch(f"/api/v1/instruments/{instrument_id}/", {"is_active": False}, format="json")
        self.assertEqual(update.status_code, 200, update.data)
        self.assertFalse(update.data["is_active"])
        self.assertEqual(len(self.client.get("/api/v1/instruments/?active=false").data["results"]), 1)

    def test_category_list_is_permission_protected_and_read_only(self):
        self.assertEqual(self.client.get("/api/v1/instrument-categories/").status_code, 401)
        self.grant("view_instrumentcategory")
        response = self.client.get("/api/v1/instrument-categories/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["slug"], "forex")
        self.assertEqual(self.client.post("/api/v1/instrument-categories/", {}, format="json").status_code, 405)

    def test_instrument_api_rejects_invalid_pair(self):
        self.grant("add_instrument")
        response = self.client.post("/api/v1/instruments/", self.payload(symbol="GBPUSD"), format="json")
        self.assertEqual(response.status_code, 400)

    def test_service_enforces_permissions(self):
        with self.assertRaises(PermissionDenied):
            InstrumentService.create_instrument(
                actor=self.user, symbol="EURUSD", display_name="Euro / US Dollar", category=self.forex,
                base_currency="EUR", quote_currency="USD", pip_size=Decimal("0.0001"), price_precision=5,
            )
