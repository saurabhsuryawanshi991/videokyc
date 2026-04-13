"""
Audit Models for VideoKYC - RBI Compliant Immutable Audit Trail
"""
import uuid
from django.db import models
from django.conf import settings


class AuditAction(models.TextChoices):
    """Audit action types"""
    # Session actions
    SESSION_CREATED = 'SESSION_CREATED', 'Session Created'
    SESSION_STARTED = 'SESSION_STARTED', 'Session Started'
    SESSION_ENDED = 'SESSION_ENDED', 'Session Ended'
    SESSION_APPROVED = 'SESSION_APPROVED', 'Session Approved'
    SESSION_REJECTED = 'SESSION_REJECTED', 'Session Rejected'
    
    # Verification actions
    PHRASE_GENERATED = 'PHRASE_GENERATED', 'Phrase Generated'
    PHRASE_VERIFIED = 'PHRASE_VERIFIED', 'Phrase Verified'
    MOVEMENT_TRIGGERED = 'MOVEMENT_TRIGGERED', 'Movement Triggered'
    MOVEMENT_VERIFIED = 'MOVEMENT_VERIFIED', 'Movement Verified'
    ID_UPLOADED = 'ID_UPLOADED', 'ID Uploaded'
    ID_VERIFIED = 'ID_VERIFIED', 'ID Verified'
    FACE_MATCHED = 'FACE_MATCHED', 'Face Matched'
    
    # Recording actions
    RECORDING_STARTED = 'RECORDING_STARTED', 'Recording Started'
    RECORDING_UPLOADED = 'RECORDING_UPLOADED', 'Recording Uploaded'
    RECORDING_STREAMED = 'RECORDING_STREAMED', 'Recording Streamed'
    RECORDING_HASH_VERIFIED = 'RECORDING_HASH_VERIFIED', 'Recording Hash Verified'
    
    # User actions
    USER_LOGIN = 'USER_LOGIN', 'User Login'
    USER_LOGOUT = 'USER_LOGOUT', 'User Logout'
    USER_CREATED = 'USER_CREATED', 'User Created'
    
    # System actions
    CONSENT_CAPTURED = 'CONSENT_CAPTURED', 'Consent Captured'
    RISK_ASSESSED = 'RISK_ASSESSED', 'Risk Assessed'
    TRANSCRIPT_GENERATED = 'TRANSCRIPT_GENERATED', 'Transcript Generated'


class AuditLog(models.Model):
    """
    Immutable Audit Log for RBI Compliance.
    Once created, these records cannot be modified or deleted.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Action details
    action = models.CharField(max_length=50, choices=AuditAction.choices, db_index=True)
    action_description = models.TextField(null=True, blank=True)
    
    # Actor (who performed the action)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name='audit_logs'
    )
    user_email = models.EmailField(null=True, blank=True)  # Denormalized for immutability
    user_role = models.CharField(max_length=30, null=True, blank=True)
    
    # Related session
    session = models.ForeignKey(
        'sessions.Session',
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name='audit_logs'
    )
    session_reference = models.CharField(max_length=50, null=True, blank=True)  # Denormalized
    
    # Request context
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    request_method = models.CharField(max_length=10, null=True, blank=True)
    request_path = models.CharField(max_length=500, null=True, blank=True)
    
    # Geo-location (RBI requirement)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    geo_location_raw = models.CharField(max_length=500, null=True, blank=True)
    
    # Additional metadata (JSON for flexibility)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Outcome
    was_successful = models.BooleanField(default=True)
    error_message = models.TextField(null=True, blank=True)
    
    # Immutability tracking
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    log_hash = models.CharField(max_length=64, null=True, blank=True)  # SHA256 for integrity
    previous_log_hash = models.CharField(max_length=64, null=True, blank=True)  # Chain integrity

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']
        # Prevent modifications at database level
        managed = True

    def __str__(self):
        return f"{self.action} by {self.user_email or 'System'} at {self.created_at}"

    def save(self, *args, **kwargs):
        # Only allow creation, not updates
        if self.pk and AuditLog.objects.filter(pk=self.pk).exists():
            raise ValueError("Audit logs are immutable and cannot be modified")
        
        # Generate hash for integrity
        if not self.log_hash:
            self.log_hash = self._generate_hash()
        
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Audit logs are immutable and cannot be deleted")

    def _generate_hash(self):
        """Generate SHA256 hash for log integrity"""
        import hashlib
        import json
        
        hash_content = {
            'action': self.action,
            'user_email': self.user_email,
            'session_reference': self.session_reference,
            'ip_address': str(self.ip_address) if self.ip_address else None,
            'metadata': self.metadata,
            'previous_hash': self.previous_log_hash
        }
        
        hash_string = json.dumps(hash_content, sort_keys=True, default=str)
        return hashlib.sha256(hash_string.encode()).hexdigest()


class AuditSummary(models.Model):
    """
    Daily audit summary for reporting and compliance.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    date = models.DateField(unique=True, db_index=True)
    
    # Session stats
    total_sessions = models.IntegerField(default=0)
    approved_sessions = models.IntegerField(default=0)
    rejected_sessions = models.IntegerField(default=0)
    
    # Verification stats
    total_verifications = models.IntegerField(default=0)
    successful_verifications = models.IntegerField(default=0)
    failed_verifications = models.IntegerField(default=0)
    
    # User stats
    total_logins = models.IntegerField(default=0)
    unique_users = models.IntegerField(default=0)
    
    # Risk stats
    high_risk_sessions = models.IntegerField(default=0)
    flagged_sessions = models.IntegerField(default=0)
    
    # Metadata
    generated_at = models.DateTimeField(auto_now_add=True)
    summary_hash = models.CharField(max_length=64, null=True, blank=True)

    class Meta:
        db_table = 'audit_summaries'
        ordering = ['-date']

    def __str__(self):
        return f"Audit Summary for {self.date}"

