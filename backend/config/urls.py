from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.routers import SimpleRouter
from rest_framework import serializers

from instruments.views import InstrumentViewSet
from instruments.category_views import InstrumentCategoryViewSet
from signals.views import SignalViewSet

api_router = SimpleRouter()
api_router.register("instruments", InstrumentViewSet, basename="instrument")
api_router.register("instrument-categories", InstrumentCategoryViewSet, basename="instrument-category")
api_router.register("signals", SignalViewSet, basename="signal")


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.CharField()


class HealthView(GenericAPIView):
    serializer_class = HealthResponseSerializer

    def get(self, request):
        return Response({"status": "ok"})

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/", include(api_router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
