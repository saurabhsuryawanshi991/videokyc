"""
Transcript Admin for VideoKYC
"""
from django.contrib import admin
from .models import SessionTranscript, TranscriptSegment, TranscriptKeyword


@admin.register(SessionTranscript)
class SessionTranscriptAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'session', 'status', 'primary_language',
        'word_count', 'duration_seconds', 'created_at', 'completed_at'
    ]
    list_filter = ['status', 'primary_language', 'model_used', 'created_at']
    search_fields = ['session__id', 'full_text']
    readonly_fields = ['id', 'created_at', 'updated_at', 'completed_at']


@admin.register(TranscriptSegment)
class TranscriptSegmentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'transcript', 'segment_number', 'speaker',
        'start_time', 'end_time', 'confidence'
    ]
    list_filter = ['speaker', 'language']
    search_fields = ['transcript__id', 'text']


@admin.register(TranscriptKeyword)
class TranscriptKeywordAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'transcript', 'keyword', 'frequency',
        'is_compliance_keyword', 'is_risk_indicator'
    ]
    list_filter = ['is_compliance_keyword', 'is_risk_indicator', 'category']
    search_fields = ['transcript__id', 'keyword']

