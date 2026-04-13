"""
Recording URLs for VideoKYC
"""
from django.urls import path
from .views import RecordingUploadView, ChunkUploadView, RecordingListView, AudioUploadView
from .views_stream import (
    RecordingStreamView, RecordingHashVerifyView, RecordingAccessLogsView
)

app_name = 'recording'

urlpatterns = [
    path('upload/', RecordingUploadView.as_view(), name='recording-upload'),
    path('audio/upload/', AudioUploadView.as_view(), name='audio-upload'),
    path('chunk/upload/', ChunkUploadView.as_view(), name='chunk-upload'),
    path('session/<uuid:session_id>/', RecordingListView.as_view(), name='recording-list'),
    path('<uuid:recording_id>/stream/', RecordingStreamView.as_view(), name='recording-stream'),
    path('hash/verify/', RecordingHashVerifyView.as_view(), name='hash-verify'),
    path('<uuid:recording_id>/access-logs/', RecordingAccessLogsView.as_view(), name='access-logs'),
]

