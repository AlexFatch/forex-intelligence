from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import InstrumentCategory
from .permissions import InstrumentCategoryPermission
from .serializers import InstrumentCategorySerializer


class InstrumentCategoryViewSet(ReadOnlyModelViewSet):
    queryset = InstrumentCategory.objects.all()
    serializer_class = InstrumentCategorySerializer
    permission_classes = (InstrumentCategoryPermission,)
