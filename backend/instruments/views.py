from rest_framework.viewsets import ModelViewSet
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from .models import Instrument
from .permissions import InstrumentPermission
from .serializers import InstrumentSerializer
from .services import InstrumentService


class InstrumentViewSet(ModelViewSet):
    queryset = Instrument.objects.select_related("category").all()
    serializer_class = InstrumentSerializer
    permission_classes = (InstrumentPermission,)
    http_method_names = ("get", "post", "put", "patch", "head", "options")

    def get_queryset(self):
        queryset = super().get_queryset()
        active = self.request.query_params.get("active")
        if active is not None:
            if active.lower() not in {"true", "false"}:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({"active": "Use true or false."})
            queryset = queryset.filter(is_active=(active.lower() == "true"))
        return queryset

    @extend_schema(parameters=[
        OpenApiParameter("active", OpenApiTypes.BOOL, description="Filter active or inactive instruments."),
    ])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.instance = InstrumentService.create_instrument(actor=self.request.user, **serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = InstrumentService.update_instrument(actor=self.request.user, instrument=self.get_object(), **serializer.validated_data)
