from rest_framework.permissions import BasePermission


class InstrumentPermission(BasePermission):
    message = "You do not have permission to access or manage instruments."

    def has_permission(self, request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action == "metadata":
            return request.user.has_perm("instruments.view_instrument")
        if view.action in {"list", "retrieve"}:
            return request.user.has_perm("instruments.view_instrument")
        if view.action == "create":
            return request.user.has_perm("instruments.add_instrument")
        if view.action in {"update", "partial_update"}:
            return request.user.has_perm("instruments.change_instrument")
        return False


class InstrumentCategoryPermission(BasePermission):
    message = "You do not have permission to view instrument categories."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated
                    and request.user.has_perm("instruments.view_instrumentcategory"))
