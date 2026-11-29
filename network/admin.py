from django.contrib import admin
from .models import PartnershipRequest, Feedback

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at", "is_resolved")
    list_filter = ("is_resolved",)
    search_fields = ("name", "email", "message")