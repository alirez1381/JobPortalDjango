from django.contrib import admin
from .models import ActivityLog

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("user", "path", "method", "status_code", "ip_address", "timestamp")
    list_filter = ("method", "status_code", "timestamp")
    search_fields = ("path", "user__username", "ip_address", "user_agent")
