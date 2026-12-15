from django.contrib import admin

from .models import Signal, SignalEvent, SignalReview, SignalRevision, TakeProfitTarget


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Signal)
class SignalAdmin(ReadOnlyAdmin):
    list_display = ("id", "origin", "status", "created_by", "created_at")
    list_filter = ("origin", "status")
    search_fields = ("id", "created_by__username")


@admin.register(SignalRevision)
class SignalRevisionAdmin(ReadOnlyAdmin):
    list_display = ("signal", "revision_number", "instrument", "direction", "signal_type", "created_at")
    list_filter = ("direction", "signal_type", "instrument")


@admin.register(TakeProfitTarget)
class TakeProfitTargetAdmin(ReadOnlyAdmin):
    list_display = ("revision", "position", "price")


@admin.register(SignalReview)
class SignalReviewAdmin(ReadOnlyAdmin):
    list_display = ("signal", "revision", "reviewer", "decision", "created_at")
    list_filter = ("decision",)


@admin.register(SignalEvent)
class SignalEventAdmin(ReadOnlyAdmin):
    list_display = ("signal", "revision", "event_type", "from_status", "to_status", "actor", "created_at")
    list_filter = ("event_type", "to_status")
