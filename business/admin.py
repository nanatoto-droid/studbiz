# business/admin.py
from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from .models import Business


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "category", "university", "is_approved", "has_logo")
    list_filter = ("category", "university", "is_approved")
    search_fields = ("name", "owner__username", "university")
    readonly_fields = ("image_preview",)
    actions = ["approve_businesses", "withdraw_approval", "delete_with_accounts"]

    def has_logo(self, obj):
        return "Yes" if obj.image else "—"
    has_logo.short_description = "Logo"

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height:180px;border-radius:8px;" />',
                obj.image.url,
            )
        return "No image uploaded."
    image_preview.short_description = "Current image"

    def approve_businesses(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f"{updated} business(es) approved.", messages.SUCCESS)
    approve_businesses.short_description = "Approve selected businesses"

    def withdraw_approval(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f"{updated} business(es) set to pending.", messages.WARNING)
    withdraw_approval.short_description = "Withdraw approval (set to pending)"

    def delete_with_accounts(self, request, queryset):
        owners = [b.owner_id for b in queryset]
        count = queryset.count()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        User.objects.filter(id__in=owners).delete()
        self.message_user(request, f"{count} listing(s) and their owner account(s) deleted.", messages.SUCCESS)
    delete_with_accounts.short_description = "Delete selected listings with their accounts"


