from rest_framework.permissions import BasePermission


ACTION_PERMISSIONS = {
    "list": "view_signal",
    "retrieve": "view_signal",
    "create": "add_signal",
    "submit": "submit_signal",
    "approve": "review_signal",
    "reject": "review_signal",
    "publish": "publish_signal",
    "cancel": "cancel_signal",
    "revise": "revise_signal",
    "revisions": "view_signal",
    "events": "view_signal",
    "reviews": "view_signal",
}


class SignalPermission(BasePermission):
    message = "You do not have permission to perform this signal action."

    def has_permission(self, request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action == "metadata":
            return request.user.has_perm("signals.view_signal")
        codename = ACTION_PERMISSIONS.get(getattr(view, "action", ""))
        if view.action == "revisions" and request.method == "POST":
            codename = "revise_signal"
        return bool(codename and request.user.has_perm(f"signals.{codename}"))
