import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from sessions.models import Session

class MovementType(models.TextChoices):
    HEAD_LEFT = 'HEAD_LEFT', 'Turn Head Left'
    HEAD_RIGHT = 'HEAD_RIGHT', 'Turn Head Right'
    HEAD_UP = 'HEAD_UP', 'Look Up'
    HEAD_DOWN = 'HEAD_DOWN', 'Look Down'
    BLINK = 'BLINK', 'Blink Eyes'
    SMILE = 'SMILE', 'Smile'

class IDType(models.TextChoices):
    PAN = 'PAN', 'PAN Card'
    AADHAAR = 'AADHAAR', 'Aadhaar Card'

class PhraseVerification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='phrase_verifications')
    phrase = models.TextField()
    phrase_words = models.JSONField(default=list)
    generated_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    spoken_text = models.TextField(null=True, blank=True)
    match_score = models.FloatField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    attempt_number = models.IntegerField(default=1)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'phrase_verifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"Phrase for {self.session_id} - {'Verified' if self.is_verified else 'Pending'}"

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

class MovementLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='movement_logs')
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    instruction_given_at = models.DateTimeField(auto_now_add=True)
    detected = models.BooleanField(default=False)
    detected_at = models.DateTimeField(null=True, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    frame_reference = models.CharField(max_length=255, null=True, blank=True)
    landmarks_data = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'movement_logs'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.movement_type} for {self.session_id} - {'Detected' if self.detected else 'Not Detected'}"

class IDVerification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='id_verifications')
    id_type = models.CharField(max_length=20, choices=IDType.choices)
    document_image_path = models.CharField(max_length=500)
    document_image_hash = models.CharField(max_length=64)
    ocr_raw_text = models.TextField(null=True, blank=True)
    extracted_name = models.CharField(max_length=200, null=True, blank=True)
    extracted_id_number = models.CharField(max_length=50, null=True, blank=True)
    extracted_dob = models.DateField(null=True, blank=True)
    ocr_confidence = models.FloatField(null=True, blank=True)
    id_number_valid = models.BooleanField(default=False)
    id_format_valid = models.BooleanField(default=False)
    face_image_path = models.CharField(max_length=500, null=True, blank=True)
    face_match_score = models.FloatField(null=True, blank=True)
    face_matched = models.BooleanField(default=False)
    live_capture_path = models.CharField(max_length=500, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    verification_errors = models.JSONField(default=list, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'id_verifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.id_type} verification for {self.session_id}"

class PhotoType(models.TextChoices):
    LIVE_CAPTURE = 'LIVE_CAPTURE', 'Live Capture'
    SELFIE = 'SELFIE', 'Selfie'
    PROFILE = 'PROFILE', 'Profile Photo'
    PANCARD = 'PANCARD', 'PAN Card'
    ADHAARCARD = 'ADHAARCARD', 'Aadhaar Card'

class SessionPhoto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='photos')
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='kyc_photos')
    photo_type = models.CharField(max_length=20, choices=PhotoType.choices, default=PhotoType.SELFIE)
    unique_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    file_path = models.CharField(max_length=500)
    file_size = models.BigIntegerField(null=True, blank=True)
    file_format = models.CharField(max_length=20, default='jpg')
    file_hash_sha256 = models.CharField(max_length=64, null=True, blank=True)
    width = models.IntegerField(null=True, blank=True)
    height = models.IntegerField(null=True, blank=True)
    encryption_key_id = models.CharField(max_length=100, null=True, blank=True)
    is_encrypted = models.BooleanField(default=True)
    access_count = models.IntegerField(default=0)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='accessed_photos')
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    retention_until = models.DateField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'session_photos'
        ordering = ['-created_at']

    def __str__(self):
        return f"Photo for Session {self.session.pk} - {self.photo_type}"

    def save(self, *args, **kwargs):
        if not self.unique_id:
            try:
                customer_name = f"{self.customer.first_name}_{self.customer.last_name}".replace(' ', '_')
            except Exception:
                customer_name = "unknown"
            self.unique_id = f"photo_{self.id}-{self.session.pk}-{customer_name}"
        if not self.retention_until:
            from datetime import timedelta
            self.retention_until = (timezone.now() + timedelta(days=3650)).date()
        super().save(*args, **kwargs)

    def increment_access(self, user):
        from django.utils import timezone
        self.access_count += 1
        self.last_accessed_at = timezone.now()
        self.last_accessed_by = user
        self.save(update_fields=['access_count', 'last_accessed_at', 'last_accessed_by'])