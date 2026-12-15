from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Instrument, InstrumentCategory


class InstrumentCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = InstrumentCategory
        fields = ("id", "slug", "name", "requires_currency_pair")


class InstrumentSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", queryset=InstrumentCategory.objects.all())

    class Meta:
        model = Instrument
        fields = (
            "id", "symbol", "display_name", "category", "base_currency", "quote_currency",
            "pip_size", "price_precision", "is_active", "created_at", "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        instance = self.instance or Instrument()
        for field, value in attrs.items():
            setattr(instance, field, value)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        return attrs
