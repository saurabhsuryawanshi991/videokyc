"""
Transcript Models for VideoKYC - Speech-to-Text Processing
"""
import uuid
from django.db import models
from django.conf import settings


class TranscriptStatus(models.TextChoices):
    """Transcript processing status"""
    PENDING = 'PENDING', 'Pending'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED', 'Failed'


class TranscriptLanguage(models.TextChoices):
    """Supported languages"""
    ENGLISH = 'en', 'English'
    HINDI = 'hi', 'Hindi'
    TAMIL = 'ta', 'Tamil'
    TELUGU = 'te', 'Telugu'
    KANNADA = 'kn', 'Kannada'
    MALAYALAM = 'ml', 'Malayalam'
    MARATHI = 'mr', 'Marathi'
    BENGALI = 'bn', 'Bengali'
    GUJARATI = 'gu', 'Gujarati'
    PUNJABI = 'pa', 'Punjabi'


class SessionTranscript(models.Model):
    """
    Session Transcript for VideoKYC.
    Stores speech-to-text transcription of KYC sessions.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        'sessions.Session',
        on_delete=models.PROTECT,
        related_name='transcripts'
    )
    
    unique_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    
    recording = models.ForeignKey(
        'recording.SessionRecording',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='transcripts'
    )
    
    # Processing status
    status = models.CharField(
        max_length=20,
        choices=TranscriptStatus.choices,
        default=TranscriptStatus.PENDING
    )
    
    # Language settings
    primary_language = models.CharField(
        max_length=5,
        choices=TranscriptLanguage.choices,
        default=TranscriptLanguage.ENGLISH
    )
    detected_languages = models.JSONField(default=list, blank=True)
    
    # Transcript content
    full_text = models.TextField(null=True, blank=True)
    word_count = models.IntegerField(default=0)
    duration_seconds = models.FloatField(null=True, blank=True)
    
    # Processing details
    model_used = models.CharField(max_length=50, default='whisper-base')
    confidence_score = models.FloatField(null=True, blank=True)
    processing_time_seconds = models.FloatField(null=True, blank=True)
    
    # Error tracking
    error_message = models.TextField(null=True, blank=True)
    retry_count = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'session_transcripts'
        ordering = ['-created_at']

    def __str__(self):
        return f"Transcript for Session {self.session_id} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.unique_id and self.session_id:
            try:
                customer = self.session.customer
                customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
            except Exception:
                customer_name = "unknown"
            self.unique_id = f"{self.id}-{self.session_id}-{customer_name}"
            
        super().save(*args, **kwargs)


class TranscriptSegment(models.Model):
    """
    Individual transcript segment with timestamps.
    Used for timeline-synced transcript display.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transcript = models.ForeignKey(
        SessionTranscript,
        on_delete=models.CASCADE,
        related_name='segments'
    )
    
    # Segment details
    segment_number = models.IntegerField()
    text = models.TextField()
    
    # Timing
    start_time = models.FloatField()  # seconds
    end_time = models.FloatField()  # seconds
    
    # Speaker identification
    speaker = models.CharField(max_length=50, null=True, blank=True)  # 'customer' or 'officer'
    speaker_confidence = models.FloatField(null=True, blank=True)
    
    # Quality metrics
    confidence = models.FloatField(null=True, blank=True)
    language = models.CharField(max_length=5, null=True, blank=True)
    
    # Word-level details (optional)
    words = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = 'transcript_segments'
        ordering = ['transcript', 'segment_number']
        unique_together = ['transcript', 'segment_number']

    def __str__(self):
        return f"Segment {self.segment_number} of Transcript {self.transcript_id}"


class TranscriptKeyword(models.Model):
    """
    Keywords and key phrases extracted from transcript.
    Used for compliance verification and risk assessment.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transcript = models.ForeignKey(
        SessionTranscript,
        on_delete=models.CASCADE,
        related_name='keywords'
    )
    
    keyword = models.CharField(max_length=100)
    category = models.CharField(max_length=50, null=True, blank=True)
    frequency = models.IntegerField(default=1)
    importance_score = models.FloatField(null=True, blank=True)
    
    # Compliance-related
    is_compliance_keyword = models.BooleanField(default=False)
    is_risk_indicator = models.BooleanField(default=False)

    class Meta:
        db_table = 'transcript_keywords'
        unique_together = ['transcript', 'keyword']

    def __str__(self):
        return f"{self.keyword} in Transcript {self.transcript_id}"

