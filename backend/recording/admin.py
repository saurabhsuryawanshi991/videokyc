"""
Recording Admin for VideoKYC
"""
from django.contrib import admin
from .models import SessionRecording, RecordingChunk, RecordingAccessLog


@admin.register(SessionRecording)
class SessionRecordingAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'session', 'status', 'file_size', 'duration_seconds',
        'is_archived', 'access_count', 'created_at'
    ]
    list_filter = ['status', 'is_archived', 'is_encrypted', 'created_at']
    search_fields = ['session__id', 'file_hash_sha256']
    readonly_fields = ['id', 'file_hash_sha256', 'created_at', 'updated_at']


@admin.register(RecordingChunk)
class RecordingChunkAdmin(admin.ModelAdmin):
    list_display = ['id', 'recording', 'chunk_number', 'chunk_size', 'received_at']
    list_filter = ['received_at']
    search_fields = ['recording__id']


@admin.register(RecordingAccessLog)
class RecordingAccessLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'recording', 'accessed_by', 'access_type', 'accessed_at', 'was_successful']
    list_filter = ['access_type', 'was_successful', 'accessed_at']
    search_fields = ['recording__id', 'accessed_by__email']
    readonly_fields = ['id', 'accessed_at']

