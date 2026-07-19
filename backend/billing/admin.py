from django.contrib import admin

from billing.models import ChangeLog


@admin.register(ChangeLog)
class ChangeLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "content_type", "object_id")
    list_filter = ("content_type",)
    readonly_fields = ("created_at", "content_type", "object_id", "changes")
    search_fields = ("object_id",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
