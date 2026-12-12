from django.contrib import admin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("document", "author", "created_at", "parent")
    list_filter = ("created_at",)
    search_fields = ("content", "document__title", "author__email")
    readonly_fields = tuple(field.name for field in Comment._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
