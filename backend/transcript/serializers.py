"""
Transcript Serializers for VideoKYC
"""
from rest_framework import serializers
from .models import SessionTranscript, TranscriptSegment, TranscriptKeyword


class TranscriptSegmentSerializer(serializers.ModelSerializer):
    """Serializer for transcript segments"""
    
    class Meta:
        model = TranscriptSegment
        fields = [
            'id', 'segment_number', 'text', 'start_time', 'end_time',
            'speaker', 'speaker_confidence', 'confidence', 'language'
        ]
        read_only_fields = ['id']


class TranscriptKeywordSerializer(serializers.ModelSerializer):
    """Serializer for transcript keywords"""
    
    class Meta:
        model = TranscriptKeyword
        fields = [
            'id', 'keyword', 'category', 'frequency',
            'importance_score', 'is_compliance_keyword', 'is_risk_indicator'
        ]
        read_only_fields = ['id']


class SessionTranscriptSerializer(serializers.ModelSerializer):
    """Serializer for session transcripts"""
    segments = TranscriptSegmentSerializer(many=True, read_only=True)
    keywords = TranscriptKeywordSerializer(many=True, read_only=True)
    
    class Meta:
        model = SessionTranscript
        fields = [
            'id', 'session', 'recording', 'status', 'primary_language',
            'detected_languages', 'full_text', 'word_count', 'duration_seconds',
            'model_used', 'confidence_score', 'processing_time_seconds',
            'error_message', 'created_at', 'completed_at', 'segments', 'keywords'
        ]
        read_only_fields = ['id', 'created_at', 'completed_at']


class TranscriptListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for transcript listings"""
    
    class Meta:
        model = SessionTranscript
        fields = [
            'id', 'session', 'status', 'primary_language',
            'word_count', 'duration_seconds', 'created_at', 'completed_at'
        ]
        read_only_fields = fields


class TranscriptRequestSerializer(serializers.Serializer):
    """Serializer for transcript generation request"""
    session_id = serializers.UUIDField()
    recording_id = serializers.UUIDField(required=False)
    language = serializers.CharField(default='en', max_length=5)
    model_size = serializers.ChoiceField(
        choices=['tiny', 'base', 'small', 'medium', 'large'],
        default='base'
    )


class TranscriptSearchSerializer(serializers.Serializer):
    """Serializer for transcript search"""
    session_id = serializers.UUIDField()
    query = serializers.CharField(max_length=200)
    case_sensitive = serializers.BooleanField(default=False)

