from django.contrib import admin

from .models import Instrument, InstrumentCategory


@admin.register(InstrumentCategory)
class InstrumentCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "requires_currency_pair")
    search_fields = ("name", "slug")


@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display = ("symbol", "display_name", "category", "is_active", "price_precision")
    list_filter = ("category", "is_active")
    search_fields = ("symbol", "display_name", "base_currency", "quote_currency")

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.signal_revisions.exists():
            return ("symbol", "category", "base_currency", "quote_currency", "pip_size", "price_precision")
        return ()
