from decimal import Decimal

from rest_framework import serializers

from instruments.models import Instrument

from .models import Signal, SignalEvent, SignalReview, SignalRevision, TakeProfitTarget
from .services import SignalService, validate_signal_terms


class PriceReadField(serializers.DecimalField):
    def to_representation(self, value):
        return format(Decimal(value).normalize(), "f")


class SignalTermsSerializer(serializers.Serializer):
    instrument = serializers.PrimaryKeyRelatedField(queryset=Instrument.objects.all())
    direction = serializers.ChoiceField(choices=SignalRevision.Direction.choices)
    signal_type = serializers.ChoiceField(choices=SignalRevision.SignalType.choices)
    entry_price = serializers.DecimalField(max_digits=24, decimal_places=12)
    entry_range_min = serializers.DecimalField(max_digits=24, decimal_places=12, required=False, allow_null=True)
    entry_range_max = serializers.DecimalField(max_digits=24, decimal_places=12, required=False, allow_null=True)
    stop_loss = serializers.DecimalField(max_digits=24, decimal_places=12)
    expires_at = serializers.DateTimeField()
    take_profit_targets = serializers.ListField(
        child=serializers.DecimalField(max_digits=24, decimal_places=12), min_length=1
    )

    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            unexpected = set(data.keys()) - set(self.fields.keys())
            if unexpected:
                raise serializers.ValidationError({key: "Unexpected field." for key in sorted(unexpected)})
        return super().to_internal_value(data)

    def validate(self, attrs):
        terms = dict(attrs)
        terms.pop("origin", None)
        terms.setdefault("entry_range_min", None)
        terms.setdefault("entry_range_max", None)
        validate_signal_terms(**terms)
        attrs.setdefault("entry_range_min", None)
        attrs.setdefault("entry_range_max", None)
        return attrs


class SignalCreateSerializer(SignalTermsSerializer):
    origin = serializers.ChoiceField(choices=Signal.Origin.choices)

    def create(self, validated_data):
        actor = self.context["request"].user
        origin = validated_data.pop("origin")
        return SignalService.create_signal(actor=actor, origin=origin, **validated_data)


class TakeProfitTargetSerializer(serializers.ModelSerializer):
    price = PriceReadField(max_digits=24, decimal_places=12, read_only=True)

    class Meta:
        model = TakeProfitTarget
        fields = ("position", "price")


class SignalRevisionReadSerializer(serializers.ModelSerializer):
    instrument = serializers.PrimaryKeyRelatedField(read_only=True)
    instrument_symbol = serializers.CharField(source="instrument.symbol", read_only=True)
    instrument_precision = serializers.IntegerField(source="instrument.price_precision", read_only=True)
    take_profit_targets = TakeProfitTargetSerializer(source="targets", many=True, read_only=True)
    authored_by = serializers.PrimaryKeyRelatedField(read_only=True)
    entry_price = PriceReadField(max_digits=24, decimal_places=12, read_only=True)
    entry_range_min = PriceReadField(max_digits=24, decimal_places=12, read_only=True)
    entry_range_max = PriceReadField(max_digits=24, decimal_places=12, read_only=True)
    stop_loss = PriceReadField(max_digits=24, decimal_places=12, read_only=True)

    class Meta:
        model = SignalRevision
        fields = (
            "id", "revision_number", "instrument", "instrument_symbol", "instrument_precision", "direction", "signal_type",
            "entry_price", "entry_range_min", "entry_range_max", "stop_loss", "take_profit_targets",
            "expires_at", "authored_by", "created_at",
        )


class SignalReadSerializer(serializers.ModelSerializer):
    current_revision = SignalRevisionReadSerializer(read_only=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Signal
        fields = ("id", "origin", "status", "created_by", "current_revision", "created_at", "updated_at")


class SignalReviewSerializer(serializers.ModelSerializer):
    reviewer = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = SignalReview
        fields = ("id", "revision", "reviewer", "decision", "reason", "created_at")


class SignalEventSerializer(serializers.ModelSerializer):
    actor = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = SignalEvent
        fields = ("id", "revision", "event_type", "from_status", "to_status", "actor", "reason", "metadata", "created_at")


class ActionReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=4000, default="")


class RejectionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=4000, allow_blank=False)

    def validate_reason(self, value):
        if not value.strip():
            raise serializers.ValidationError("A rejection reason is required.")
        return value.strip()
