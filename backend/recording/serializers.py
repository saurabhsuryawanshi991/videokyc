"""
Recording Serializers for VideoKYC
"""
from rest_framework import serializers
from .models import SessionRecording, RecordingChunk, RecordingAccessLog


class SessionRecordingSerializer(serializers.ModelSerializer):
    """Serializer for session recordings"""
    
    class Meta:
        model = SessionRecording
        fields = [
            'id', 'session', 'status', 'file_size', 'file_format',
            'file_hash_sha256', 'is_encrypted', 'duration_seconds',
            'video_width', 'video_height', 'started_at', 'ended_at',
            'access_count', 'is_archived', 'retention_until',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'file_hash_sha256', 'created_at', 'updated_at']


class RecordingUploadSerializer(serializers.Serializer):
    """Serializer for recording upload"""
    session_id = serializers.UUIDField()
    recording_file = serializers.FileField()
    started_at = serializers.DateTimeField(required=False)
    ended_at = serializers.DateTimeField(required=False)


class RecordingChunkSerializer(serializers.ModelSerializer):
    """Serializer for recording chunks"""
    
    class Meta:
        model = RecordingChunk
        fields = ['id', 'recording', 'chunk_number', 'chunk_size', 'chunk_hash', 'received_at']
        read_only_fields = ['id', 'received_at']


class ChunkUploadSerializer(serializers.Serializer):
    """Serializer for chunk upload"""
    session_id = serializers.UUIDField()
    recording_id = serializers.UUIDField(required=False)
    chunk_number = serializers.IntegerField()
    total_chunks = serializers.IntegerField()
    chunk_file = serializers.FileField()
    is_last_chunk = serializers.BooleanField(default=False)


class RecordingAccessLogSerializer(serializers.ModelSerializer):
    """Serializer for access logs"""
    accessed_by_email = serializers.CharField(source='accessed_by.email', read_only=True)
    
    class Meta:
        model = RecordingAccessLog
        fields = [
            'id', 'recording', 'accessed_by', 'accessed_by_email',
            'accessed_at', 'access_type', 'ip_address', 'was_successful'
        ]
        read_only_fields = ['id', 'accessed_at']


class RecordingHashVerifySerializer(serializers.Serializer):
    """Serializer for hash verification"""
    recording_id = serializers.UUIDField()
    expected_hash = serializers.CharField(required=False)


class StreamingTokenSerializer(serializers.Serializer):
    """Serializer for streaming token generation"""
    recording_id = serializers.UUIDField()
    expires_in_minutes = serializers.IntegerField(default=30, min_value=5, max_value=120)

