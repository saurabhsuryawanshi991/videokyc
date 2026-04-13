"""
Audit Admin for VideoKYC
"""
from django.contrib import admin
from .models import AuditLog, AuditSummary


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'action', 'user_email', 'session_reference',
        'ip_address', 'was_successful', 'created_at'
    ]
    list_filter = ['action', 'was_successful', 'created_at', 'user_role']
    search_fields = ['user_email', 'session_reference', 'ip_address']
    readonly_fields = [
        'id', 'action', 'action_description', 'user', 'user_email',
        'user_role', 'session', 'session_reference', 'ip_address',
        'user_agent', 'request_method', 'request_path', 'latitude',
        'longitude', 'geo_location_raw', 'metadata', 'was_successful',
        'error_message', 'created_at', 'log_hash', 'previous_log_hash'
    ]
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        return False  # Audit logs are created programmatically only
    
    def has_change_permission(self, request, obj=None):
        return False  # Audit logs are immutable
    
    def has_delete_permission(self, request, obj=None):
        return False  # Audit logs cannot be deleted


@admin.register(AuditSummary)
class AuditSummaryAdmin(admin.ModelAdmin):
    list_display = [
        'date', 'total_sessions', 'approved_sessions', 'rejected_sessions',
        'total_verifications', 'high_risk_sessions', 'generated_at'
    ]
    list_filter = ['date']
    readonly_fields = [
        'id', 'date', 'total_sessions', 'approved_sessions', 'rejected_sessions',
        'total_verifications', 'successful_verifications', 'failed_verifications',
        'total_logins', 'unique_users', 'high_risk_sessions', 'flagged_sessions',
        'generated_at', 'summary_hash'
    ]
    date_hierarchy = 'date'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

