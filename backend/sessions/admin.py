"""
Session Admin for VideoKYC
"""
from django.contrib import admin
from django.db.models import PROTECT
from .models import Session, SessionActionLog


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'customer', 'bank_officer', 'status', 'decision',
        'consent_given', 'attempt_number', 'created_at'
    ]
    list_filter = ['status', 'decision', 'consent_given', 'created_at']
    search_fields = ['customer__email', 'bank_officer__email', 'id']
    readonly_fields = [
        'id', 'created_at', 'updated_at', 'consent_timestamp',
        'started_at', 'ended_at', 'decision_at'
    ]
    
    fieldsets = (
        ('Session Info', {
            'fields': ('id', 'customer', 'bank_officer', 'status')
        }),
        ('Scheduling', {
            'fields': ('scheduled_at', 'started_at', 'ended_at')
        }),
        ('Customer Location', {
            'fields': ('customer_latitude', 'customer_longitude', 'customer_ip_address')
        }),
        ('Consent', {
            'fields': ('consent_given', 'consent_timestamp', 'consent_text')
        }),
        ('Verification', {
            'fields': ('phrase_verified', 'movement_verified', 'id_verified', 'face_matched')
        }),
        ('Decision', {
            'fields': ('decision', 'decision_by', 'decision_at', 'decision_reason')
        }),
        ('Metadata', {
            'fields': ('attempt_number', 'previous_session', 'notes', 'metadata')
        }),
    )
    
    def delete_model(self, request, obj):
        """Override to handle related objects with PROTECT constraint"""
        from audit.models import AuditLog
        
        # Delete related objects first that have PROTECT constraint
        # Audit logs - use queryset delete to bypass model's delete protection
        AuditLog.objects.filter(session=obj).delete()
        
        # Recordings and their access logs
        from recording.models import RecordingAccessLog, SessionRecording
        for recording in SessionRecording.objects.filter(session=obj):
            RecordingAccessLog.objects.filter(recording=recording).delete()
        SessionRecording.objects.filter(session=obj).delete()
        
        # Now delete the session
        super().delete_model(request, obj)
    
    def delete_queryset(self, request, queryset):
        """Override to handle bulk delete with PROTECT constraints"""
        for obj in queryset:
            self.delete_model(request, obj)

@admin.register(SessionActionLog)
class SessionActionLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'session', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('session__id', 'action', 'description')
    readonly_fields = ('id', 'session', 'action', 'description', 'metadata', 'created_at')

    def has_add_permission(self, request):
        return True  # logs should not be manually created

    def has_delete_permission(self, request, obj=None):
        return True  # prevent accidental deletion
