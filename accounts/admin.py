
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Incident, Notification, AuditLog


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ('SecureBiz Details', {'fields': ('role',)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('SecureBiz Details', {'fields': ('role',)}),
    )


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'severity',
        'status',
        'reported_by',
        'created_at',
    )

    list_filter = ('severity', 'status', 'created_at')

    search_fields = ('title', 'description')

    readonly_fields = ('created_at', 'updated_at')
    @admin.register(AuditLog)
    class AuditLogAdmin(admin.ModelAdmin):
        list_display = ('user', 'action', 'created_at')
        list_filter = ('created_at',)
        search_fields = ('user__username', 'action')
