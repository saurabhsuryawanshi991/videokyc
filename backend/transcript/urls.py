"""
Transcript URLs for VideoKYC
"""
from django.urls import path
from .views import (
    TranscriptGenerateView, TranscriptDetailView, TranscriptListView,
    TranscriptSegmentsView, TranscriptSearchView, TranscriptStatusView,
    TranscriptDownloadView
)

app_name = 'transcript'

urlpatterns = [
    path('generate/', TranscriptGenerateView.as_view(), name='generate'),
    path('<uuid:id>/', TranscriptDetailView.as_view(), name='detail'),
    path('session/<uuid:session_id>/', TranscriptListView.as_view(), name='list'),
    path('<uuid:transcript_id>/segments/', TranscriptSegmentsView.as_view(), name='segments'),
    path('search/', TranscriptSearchView.as_view(), name='search'),
    path('<uuid:transcript_id>/status/', TranscriptStatusView.as_view(), name='status'),
    path('<uuid:transcript_id>/download/', TranscriptDownloadView.as_view(), name='download'),
]

