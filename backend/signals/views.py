from django.db.models import Prefetch
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema, inline_serializer

from .models import Signal, SignalEvent, SignalReview, SignalRevision, TakeProfitTarget
from .permissions import SignalPermission
from .serializers import (
    ActionReasonSerializer,
    RejectionSerializer,
    SignalCreateSerializer,
    SignalEventSerializer,
    SignalReadSerializer,
    SignalReviewSerializer,
    SignalRevisionReadSerializer,
    SignalTermsSerializer,
)
from .services import SignalService


def _page_schema(name, item_serializer):
    return inline_serializer(
        name=name,
        fields={
            "count": serializers.IntegerField(),
            "next": serializers.URLField(allow_null=True),
            "previous": serializers.URLField(allow_null=True),
            "results": item_serializer(many=True),
        },
    )


class SignalViewSet(GenericViewSet):
    permission_classes = (SignalPermission,)
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        queryset = Signal.objects.select_related("created_by", "current_revision__instrument", "approved_revision")
        queryset = queryset.prefetch_related(Prefetch("current_revision__targets", queryset=TakeProfitTarget.objects.order_by("position")))
        params = self.request.query_params
        for field, choices in (
            ("direction", SignalRevision.Direction.values),
            ("origin", Signal.Origin.values),
            ("status", Signal.Status.values),
        ):
            value = params.get(field)
            if value is not None:
                value = value.lower()
                if value not in choices:
                    raise ValidationError({field: f"Unsupported value. Choose from: {', '.join(choices)}."})
                queryset = queryset.filter(**{f"current_revision__{field}" if field == "direction" else field: value})
        instrument = params.get("instrument")
        if instrument is not None:
            if instrument.isdigit():
                queryset = queryset.filter(current_revision__instrument_id=int(instrument))
            else:
                queryset = queryset.filter(current_revision__instrument__symbol=instrument.upper())
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return SignalCreateSerializer
        return SignalReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = SignalCreateSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        signal = serializer.save()
        return Response(SignalReadSerializer(signal, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED)

    @extend_schema(parameters=[
        OpenApiParameter("instrument", OpenApiTypes.STR, description="Instrument database ID or canonical symbol."),
        OpenApiParameter("direction", OpenApiTypes.STR, enum=SignalRevision.Direction.values),
        OpenApiParameter("origin", OpenApiTypes.STR, enum=Signal.Origin.values),
        OpenApiParameter("status", OpenApiTypes.STR, enum=Signal.Status.values),
    ])
    def list(self, request, *args, **kwargs):
        signals = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(signals)
        if page is not None:
            serializer = SignalReadSerializer(page, many=True, context=self.get_serializer_context())
            return self.get_paginated_response(serializer.data)
        return Response(SignalReadSerializer(signals, many=True, context=self.get_serializer_context()).data)

    def retrieve(self, request, *args, **kwargs):
        return Response(SignalReadSerializer(self.get_object(), context=self.get_serializer_context()).data)

    def _serialize_signal(self, signal):
        signal = Signal.objects.select_related("created_by", "current_revision__instrument", "approved_revision").prefetch_related("current_revision__targets").get(pk=signal.pk)
        return Response(SignalReadSerializer(signal, context=self.get_serializer_context()).data)

    def _serialize_history_page(self, queryset, serializer_class):
        page = self.paginate_queryset(queryset)
        items = page if page is not None else queryset
        data = serializer_class(items, many=True, context=self.get_serializer_context()).data
        return self.get_paginated_response(data) if page is not None else Response(data)

    @extend_schema(request=None, responses=SignalReadSerializer)
    @action(detail=True, methods=("post",))
    def submit(self, request, pk=None):
        signal = SignalService.submit_for_review(actor=request.user, signal_id=pk)
        return self._serialize_signal(signal)

    @extend_schema(request=ActionReasonSerializer, responses=SignalReadSerializer)
    @action(detail=True, methods=("post",))
    def approve(self, request, pk=None):
        serializer = ActionReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        signal = SignalService.approve(actor=request.user, signal_id=pk, reason=serializer.validated_data["reason"])
        return self._serialize_signal(signal)

    @extend_schema(request=RejectionSerializer, responses=SignalReadSerializer)
    @action(detail=True, methods=("post",))
    def reject(self, request, pk=None):
        serializer = RejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        signal = SignalService.reject(actor=request.user, signal_id=pk, reason=serializer.validated_data["reason"])
        return self._serialize_signal(signal)

    @extend_schema(request=ActionReasonSerializer, responses=SignalReadSerializer)
    @action(detail=True, methods=("post",))
    def publish(self, request, pk=None):
        serializer = ActionReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        signal = SignalService.publish(actor=request.user, signal_id=pk)
        return self._serialize_signal(signal)

    @extend_schema(request=RejectionSerializer, responses=SignalReadSerializer)
    @action(detail=True, methods=("post",))
    def cancel(self, request, pk=None):
        serializer = RejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        signal = SignalService.cancel(actor=request.user, signal_id=pk, reason=serializer.validated_data["reason"])
        return self._serialize_signal(signal)

    @extend_schema(methods=["GET"], responses=_page_schema("SignalRevisionPage", SignalRevisionReadSerializer))
    @extend_schema(methods=["POST"], request=SignalTermsSerializer, responses=SignalReadSerializer)
    @action(detail=True, methods=("get", "post"))
    def revisions(self, request, pk=None):
        if request.method == "POST":
            serializer = SignalTermsSerializer(data=request.data, context=self.get_serializer_context())
            serializer.is_valid(raise_exception=True)
            signal = SignalService.revise_signal(actor=request.user, signal_id=pk, **serializer.validated_data)
            return self._serialize_signal(signal)
        signal = self.get_object()
        revisions = signal.revisions.select_related("instrument", "authored_by").prefetch_related("targets")
        return self._serialize_history_page(revisions, SignalRevisionReadSerializer)

    @extend_schema(responses=_page_schema("SignalEventPage", SignalEventSerializer))
    @action(detail=True, methods=("get",))
    def events(self, request, pk=None):
        signal = self.get_object()
        events = SignalEvent.objects.filter(signal=signal).select_related("actor", "revision")
        return self._serialize_history_page(events, SignalEventSerializer)

    @extend_schema(responses=_page_schema("SignalReviewPage", SignalReviewSerializer))
    @action(detail=True, methods=("get",))
    def reviews(self, request, pk=None):
        signal = self.get_object()
        reviews = SignalReview.objects.filter(signal=signal).select_related("reviewer", "revision")
        return self._serialize_history_page(reviews, SignalReviewSerializer)
