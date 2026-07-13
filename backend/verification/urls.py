"""
Verification URLs for VideoKYC
"""
from django.urls import path
from .views import PhraseGenerateView, PhraseVerifyView, PhraseConfirmView, MovementTriggerView
from .views_movement import MovementVerifyView, IDUploadView, IDVerifyView, PublicIDUploadView, SessionIDDocumentsView, PANCaptureView, DMSDownloadView
from .views_face import FaceMatchView, VerificationSummaryView, PhotoCaptureView, PANFaceMatchView, PublicPANFaceMatchView, PANExtractAndMatchView
from recording.views import RecordingUploadView

app_name = 'verification'

urlpatterns = [
    # Phrase verification
    path('phrase/generate/', PhraseGenerateView.as_view(), name='phrase-generate'),
    path('phrase/verify/', PhraseVerifyView.as_view(), name='phrase-verify'),
    path('phrase/confirm/', PhraseConfirmView.as_view(), name='phrase-confirm'),
    
    # Movement/Liveness detection
    path('movement/trigger/', MovementTriggerView.as_view(), name='movement-trigger'),
    path('movement/verify/', MovementVerifyView.as_view(), name='movement-verify'),
    
    # ID document verification
    path('id/upload/', IDUploadView.as_view(), name='id-upload'),
    path('id/upload/public/', PublicIDUploadView.as_view(), name='id-upload-public'),
    path('id/<uuid:verification_id>/', IDVerifyView.as_view(), name='id-verify'),
    path('id/session/<uuid:session_id>/', SessionIDDocumentsView.as_view(), name='session-id-documents'),
    path('id/pan-capture/', PANCaptureView.as_view(), name='pan-capture'),
    path('id/recording-capture/', RecordingUploadView.as_view(), name='recording-capture'),
    
    # DMS download
    path('dms/download/<str:dms_id>', DMSDownloadView.as_view(), name='dms-download'),
    
    # Face match
    path('face/match/', FaceMatchView.as_view(), name='face-match'),
    path('face/pan/match/', PANFaceMatchView.as_view(), name='pan-face-match'),
    path('face/pan/match/public/', PublicPANFaceMatchView.as_view(), name='pan-face-match-public'),
    path('face/pan/extract-and-match/', PANExtractAndMatchView.as_view(), name='pan-extract-and-match'),
    
    # Photo capture
    path('photo/capture/', PhotoCaptureView.as_view(), name='photo-capture'),
    
    # Summary
    path('summary/<uuid:session_id>/', VerificationSummaryView.as_view(), name='verification-summary'),
]

