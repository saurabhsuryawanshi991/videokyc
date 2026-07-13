"""
Session Models for VideoKYC - RBI Compliant V-CIP
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone

class KYCStep(models.TextChoices):
    CONSENT = "CONSENT", "Consent"
    PHOTO = "PHOTO", "Photo Capture"
    PAN = "PAN", "PAN Capture"
    FACE = "FACE", "Face Match"
    MOVEMENT = "MOVEMENT", "Movement"
    PHRASE = "PHRASE", "Phrase"
    COMPLETED = "COMPLETED", "Completed"

class SessionStatus(models.TextChoices):
    """Session status choices"""
    SCHEDULED = 'SCHEDULED', 'Scheduled'
    WAITING = 'WAITING', 'Waiting'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    VERIFICATION_PENDING = 'VERIFICATION_PENDING', 'Verification Pending'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'
    EXPIRED = 'EXPIRED', 'Expired'
    CANCELLED = 'CANCELLED', 'Cancelled'
    FAILED = 'FAILED', 'Failed'


class Session(models.Model):
    """
    Video KYC Session Model - RBI V-CIP Compliant
    Stores all session data including geo-location, consent, and audit trail
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Participants
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='kyc_sessions_as_customer'
    )
    bank_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='kyc_sessions_as_officer',
        null=True, blank=True
    )
    
    # Session Status
    status = models.CharField(
        max_length=30,
        choices=SessionStatus.choices,
        default=SessionStatus.SCHEDULED,
        db_index=True
    )

    current_step = models.CharField(
        max_length=20,
        choices=KYCStep.choices,
        default=KYCStep.CONSENT
    )
    
    # Scheduling
    scheduled_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # RBI Compliance - Geo Location
    customer_latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    customer_longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    customer_ip_address = models.GenericIPAddressField(null=True, blank=True)
    customer_user_agent = models.TextField(null=True, blank=True)
    customer_device_info = models.JSONField(default=dict, blank=True)
    
    # Bank Officer Location
    officer_latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    officer_longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    officer_ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    # RBI Compliance - Consent
    consent_given = models.BooleanField(default=False)
    consent_timestamp = models.DateTimeField(null=True, blank=True)
    consent_text = models.TextField(null=True, blank=True)
    consent_recording_reference = models.CharField(max_length=255, null=True, blank=True)
    
    # Verification Results
    phrase_verified = models.BooleanField(default=False)
    movement_verified = models.BooleanField(default=False)
    id_verified = models.BooleanField(default=False)
    face_matched = models.BooleanField(default=False)
    face_match_score = models.FloatField(null=True, blank=True, help_text="Face matching score (0-1)")
    photo_captured = models.BooleanField(default=False)
    pan_captured = models.BooleanField(default=False)
    recording_captured = models.BooleanField(default=False)
    
    # Decision
    decision = models.CharField(max_length=20, null=True, blank=True)
    decision_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='kyc_decisions',
        null=True, blank=True
    )
    decision_at = models.DateTimeField(null=True, blank=True)
    decision_reason = models.TextField(null=True, blank=True)
    
    # Video Call Details
    webrtc_session_id = models.CharField(max_length=255, null=True, blank=True)
    video_quality = models.CharField(max_length=20, null=True, blank=True)
    connection_stable = models.BooleanField(default=True)
    
    # Retry tracking
    attempt_number = models.IntegerField(default=1)
    previous_session = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='retry_sessions'
    )
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    notes = models.TextField(null=True, blank=True)
    
    # Audit Fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # RBI Compliance - Archival
    is_archived = models.BooleanField(default=False)
    archive_date = models.DateTimeField(null=True, blank=True)
    retention_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'kyc_sessions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['bank_officer', 'status']),
        ]

    def __str__(self):
        return f"Session {self.id} - {self.customer.email} - {self.status}"

    def save(self, *args, **kwargs):
        # Set retention period (10 years as per RBI)
        if not self.retention_until and self.created_at:
            from datetime import timedelta
            self.retention_until = (self.created_at + timedelta(days=3650)).date()
        super().save(*args, **kwargs)

    @property
    def reference_number(self):
        """Generate a human-readable reference number"""
        return f"KYC-{self.id.hex[:6].upper()}"

    @property
    def duration_seconds(self):
        if self.started_at and self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None

    @property
    def is_expired(self):
        if self.status == SessionStatus.SCHEDULED and self.scheduled_at:
            timeout = settings.VIDEOKYC_SETTINGS['SESSION_TIMEOUT_MINUTES']
            return timezone.now() > self.scheduled_at + timezone.timedelta(minutes=timeout)
        return False

    def start_session(self, officer):
        """Start the KYC session"""
        self.bank_officer = officer
        self.status = SessionStatus.IN_PROGRESS
        self.started_at = timezone.now()
        self.save()

    def end_session(self, status=SessionStatus.VERIFICATION_PENDING):
        """End the KYC session"""
        self.status = status
        self.ended_at = timezone.now()
        self.save()

    def approve(self, officer, reason=''):
        """Approve the KYC"""
        self.status = SessionStatus.APPROVED
        self.decision = 'APPROVED'
        self.decision_by = officer
        self.decision_at = timezone.now()
        self.decision_reason = reason
        self.save()
        
        # Update customer KYC status
        self.customer.is_kyc_complete = True
        self.customer.is_verified = True
        self.customer.save()

    def reject(self, officer, reason):
        """Reject the KYC"""
        self.status = SessionStatus.REJECTED
        self.decision = 'REJECTED'
        self.decision_by = officer
        self.decision_at = timezone.now()
        self.decision_reason = reason
        self.save()


class SessionOTP(models.Model):
    """
    OTP for email-based session access - allows customers to join without password login
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name='otps'
    )
    otp_code = models.CharField(max_length=6)  # 6-digit OTP
    email = models.EmailField()  # Customer email

    # Validity
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)

    # Security
    attempts = models.IntegerField(default=0)  # Failed attempts count
    max_attempts = models.IntegerField(default=5)  # Max allowed attempts
    is_locked = models.BooleanField(default=False)

    # Access token generated after successful OTP verification
    access_token = models.CharField(max_length=255, null=True, blank=True)
    access_token_expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'session_otps'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['session', 'otp_code']),
            models.Index(fields=['email', 'created_at']),
            models.Index(fields=['access_token']),
        ]

    def __str__(self):
        return f"OTP for Session {self.session_id} - {self.email}"

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        return not self.is_used and not self.is_expired and not self.is_locked

    def verify(self, otp_code):
        """Verify OTP and return True if valid"""
        if not self.is_valid:
            return False

        if self.otp_code != otp_code:
            self.attempts += 1
            if self.attempts >= self.max_attempts:
                self.is_locked = True
            self.save()
            return False

        # OTP is correct - mark as used and generate access token
        import secrets
        self.is_used = True
        self.used_at = timezone.now()
        self.access_token = secrets.token_urlsafe(32)
        # Access token valid for 2 hours
        self.access_token_expires_at = timezone.now() + timezone.timedelta(hours=2)
        self.save()
        return True

    @classmethod
    def generate_otp(cls, session, email, valid_minutes=30):
        """Generate a new OTP for a session"""
        import secrets

        # Invalidate any existing unused OTPs for this session/email
        cls.objects.filter(
            session=session,
            email=email,
            is_used=False
        ).update(is_used=True)

        # Generate 6-digit OTP
        otp_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])

        otp = cls.objects.create(
            session=session,
            email=email,
            otp_code=otp_code,
            expires_at=timezone.now() + timezone.timedelta(minutes=valid_minutes)
        )
        return otp

    @classmethod
    def verify_access_token(cls, token):
        """Verify access token and return session if valid"""
        try:
            otp = cls.objects.get(
                access_token=token,
                is_used=True
            )
            if otp.access_token_expires_at and timezone.now() < otp.access_token_expires_at:
                return otp.session
        except cls.DoesNotExist:
            pass
        return None


class SessionActionLog(models.Model):
    """
    Session Action Log - tracks all actions/events during a KYC session
    """
    # Dictionary mapping action keys to their display labels
    # Usage: ACTION_TYPES['PAN_CAPTURED'] returns 'PAN Card Captured'
    ACTION_TYPES = {
        'SESSION_STARTED': 'Session Started',
        'SESSION_ENDED': 'Session Ended',
        'CALL_STARTED': 'Video Call Started',
        'CALL_ENDED': 'Video Call Ended',
        'CONSENT_GIVEN': 'Consent Given',
        'ID_DOCUMENT_UPLOADED': 'ID Document Uploaded',
        'ID_VERIFIED': 'ID Document Verified',
        'PAN_CAPTURED': 'PAN Card Captured',
        'FACE_CAPTURED': 'Face Captured',
        'FACE_MATCHED': 'Face Matched',
        'PAN_FACE_MATCHED': 'PAN Face Matched',
        'PHRASE_GENERATED': 'Phrase Generated',
        'PHRASE_VERIFIED': 'Phrase Verified',
        'MOVEMENT_TRIGGERED': 'Movement Triggered',
        'MOVEMENT_VERIFIED': 'Movement Verified',
        'PHOTO_CAPTURED': 'Photo Captured',
        'RECORDING_STARTED': 'Recording Started',
        'RECORDING_CAPTURED': 'Recording Captured',
        'KYC_APPROVED': 'KYC Approved',
        'KYC_REJECTED': 'KYC Rejected',
    }
    
    # Django choices require list of tuples (value, label)
    ACTION_TYPE_CHOICES = [(k, v) for k, v in ACTION_TYPES.items()]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='action_logs')
    action = models.CharField(max_length=30, choices=ACTION_TYPE_CHOICES)
    description = models.TextField(blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'session_action_logs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.action} - {self.session.id} - {self.created_at}"

