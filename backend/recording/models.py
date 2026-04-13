import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from sessions.models import Session


class RecordingStatus(models.TextChoices):
    RECORDING = 'RECORDING', 'Recording'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED', 'Failed'
    ARCHIVED = 'ARCHIVED', 'Archived'


class SessionRecording(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        Session,
        on_delete=models.PROTECT,
        related_name='recordings'
    )
    unique_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, choices=RecordingStatus.choices, default=RecordingStatus.RECORDING)
    file_path = models.CharField(max_length=500)
    file_size = models.BigIntegerField(null=True, blank=True)
    file_format = models.CharField(max_length=20, default='webm')
    file_hash_sha256 = models.CharField(max_length=64, null=True, blank=True)
    encryption_key_id = models.CharField(max_length=100, null=True, blank=True)
    is_encrypted = models.BooleanField(default=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    video_width = models.IntegerField(null=True, blank=True)
    video_height = models.IntegerField(null=True, blank=True)
    video_bitrate = models.IntegerField(null=True, blank=True)
    audio_bitrate = models.IntegerField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    total_chunks = models.IntegerField(default=0)
    chunks_received = models.IntegerField(default=0)
    access_count = models.IntegerField(default=0)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                         null=True, blank=True, related_name='accessed_recordings')
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    archive_storage_path = models.CharField(max_length=500, null=True, blank=True)
    retention_until = models.DateField(null=True, blank=True)
    is_immutable = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'session_recordings'
        ordering = ['-created_at']

    def __str__(self):
        return f"Recording for Session {self.session.pk} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.unique_id and self.session:
            try:
                customer = getattr(self.session, 'customer', None)
                if customer:
                    customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
                else:
                    customer_name = "unknown"
            except Exception:
                customer_name = "unknown"
            self.unique_id = f"{self.id}-{self.session.pk}-{customer_name}"

        if not self.retention_until:
            self.retention_until = (timezone.now() + timedelta(days=3650)).date()

        super().save(*args, **kwargs)

    def increment_access(self, user):
        self.access_count += 1
        self.last_accessed_at = timezone.now()
        self.last_accessed_by = user
        self.save(update_fields=['access_count', 'last_accessed_at', 'last_accessed_by'])


class RecordingChunk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recording = models.ForeignKey(SessionRecording, on_delete=models.CASCADE, related_name='chunks')
    chunk_number = models.IntegerField()
    chunk_size = models.IntegerField()
    chunk_hash = models.CharField(max_length=64)
    file_path = models.CharField(max_length=500)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'recording_chunks'
        unique_together = ['recording', 'chunk_number']
        ordering = ['chunk_number']

    def __str__(self):
        return f"Chunk {self.chunk_number} of Recording {self.recording.pk}"


class RecordingAccessLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recording = models.ForeignKey(SessionRecording, on_delete=models.PROTECT, related_name='access_logs')
    accessed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    accessed_at = models.DateTimeField(auto_now_add=True)
    access_type = models.CharField(max_length=20)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(null=True, blank=True)
    was_successful = models.BooleanField(default=True)
    error_message = models.TextField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'recording_access_logs'
        ordering = ['-accessed_at']

    def __str__(self):
        return f"Access to {self.recording.pk} by {self.accessed_by.pk}"