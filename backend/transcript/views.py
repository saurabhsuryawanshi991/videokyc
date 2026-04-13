"""
Transcript Views for VideoKYC
"""
import logging
from rest_framework import views, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import SessionTranscript, TranscriptSegment, TranscriptStatus
from .serializers import (
    SessionTranscriptSerializer, TranscriptListSerializer,
    TranscriptSegmentSerializer, TranscriptRequestSerializer,
    TranscriptSearchSerializer
)
from sessions.models import Session
from users.permissions import IsBankUser, CanViewRecordings
from audit.utils import log_audit

logger = logging.getLogger('videokyc')


class TranscriptGenerateView(views.APIView):
    """Trigger transcript generation for a session"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def post(self, request):
        serializer = TranscriptRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(
            Session,
            id=serializer.validated_data['session_id']
        )
        
        # Check if transcript already exists
        existing = SessionTranscript.objects.filter(
            session=session,
            status__in=[TranscriptStatus.PENDING, TranscriptStatus.PROCESSING]
        ).first()
        
        if existing:
            return Response({
                'success': True,
                'message': 'Transcript already being processed',
                'transcript_id': str(existing.id),
                'status': existing.status
            })
        
        # Create transcript record
        transcript = SessionTranscript.objects.create(
            session=session,
            recording_id=serializer.validated_data.get('recording_id'),
            primary_language=serializer.validated_data.get('language', 'en'),
            model_used=f"whisper-{serializer.validated_data.get('model_size', 'small')}"
        )
        
        # Trigger async processing (with fallback for development)
        try:
            from .tasks import process_transcript
            process_transcript.delay(str(transcript.id))
        except Exception as e:
            logger.warning(f"Celery unavailable, transcript will need manual processing: {str(e)}")
        
        log_audit(
            request=request,
            action='TRANSCRIPT_GENERATED',
            user=request.user,
            session=session,
            metadata={'transcript_id': str(transcript.id)}
        )
        
        return Response({
            'success': True,
            'message': 'Transcript generation started',
            'transcript_id': str(transcript.id)
        }, status=status.HTTP_202_ACCEPTED)


class TranscriptDetailView(generics.RetrieveAPIView):
    """Get transcript details"""
    serializer_class = SessionTranscriptSerializer
    permission_classes = [IsAuthenticated, IsBankUser]
    queryset = SessionTranscript.objects.all()
    lookup_field = 'id'


class TranscriptListView(generics.ListAPIView):
    """List transcripts for a session"""
    serializer_class = TranscriptListSerializer
    permission_classes = [IsAuthenticated, IsBankUser]

    def get_queryset(self):
        session_id = self.kwargs.get('session_id')
        return SessionTranscript.objects.filter(session_id=session_id)


class TranscriptSegmentsView(generics.ListAPIView):
    """Get transcript segments"""
    serializer_class = TranscriptSegmentSerializer
    permission_classes = [IsAuthenticated, IsBankUser]

    def get_queryset(self):
        transcript_id = self.kwargs.get('transcript_id')
        return TranscriptSegment.objects.filter(transcript_id=transcript_id)


class TranscriptSearchView(views.APIView):
    """Search within transcript"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def post(self, request):
        serializer = TranscriptSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        transcript = SessionTranscript.objects.filter(
            session_id=serializer.validated_data['session_id'],
            status=TranscriptStatus.COMPLETED
        ).first()
        
        if not transcript:
            return Response({
                'success': False,
                'message': 'No completed transcript found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        query = serializer.validated_data['query']
        case_sensitive = serializer.validated_data['case_sensitive']
        
        # Search in segments
        if case_sensitive:
            segments = transcript.segments.filter(text__contains=query)
        else:
            segments = transcript.segments.filter(text__icontains=query)
        
        return Response({
            'success': True,
            'transcript_id': str(transcript.id),
            'query': query,
            'matches': TranscriptSegmentSerializer(segments, many=True).data,
            'match_count': segments.count()
        })


class TranscriptStatusView(views.APIView):
    """Check transcript processing status"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def get(self, request, transcript_id):
        transcript = get_object_or_404(SessionTranscript, id=transcript_id)
        
        return Response({
            'success': True,
            'transcript_id': str(transcript.id),
            'status': transcript.status,
            'progress': self._get_progress(transcript),
            'error_message': transcript.error_message
        })
    
    def _get_progress(self, transcript):
        if transcript.status == TranscriptStatus.COMPLETED:
            return 100
        elif transcript.status == TranscriptStatus.PROCESSING:
            return 50
        elif transcript.status == TranscriptStatus.PENDING:
            return 0
        return -1  # Failed


class TranscriptDownloadView(views.APIView):
    """Download transcript as text file"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def get(self, request, transcript_id):
        from django.http import HttpResponse
        import json
        
        transcript = get_object_or_404(SessionTranscript, id=transcript_id)
        
        if transcript.status != TranscriptStatus.COMPLETED:
            return Response({
                'success': False,
                'message': 'Transcript not yet completed'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Build transcript text
        lines = []
        lines.append(f"Video KYC Transcript")
        lines.append(f"Session ID: {transcript.session_id}")
        lines.append(f"Generated: {transcript.completed_at}")
        lines.append(f"Language: {transcript.detected_languages}")
        lines.append(f"Word Count: {transcript.word_count}")
        lines.append(f"Confidence Score: {transcript.confidence_score:.2f}")
        lines.append("")
        lines.append("=" * 50)
        
        # Add segments with timestamps
        segments = transcript.segments.all().order_by('start_time')
        for seg in segments:
            speaker = seg.speaker or "Unknown"
            lines.append(f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {speaker}:")
            lines.append(f"  {seg.text}")
            lines.append("")
        
        # Add keywords
        if transcript.keywords.exists():
            lines.append("\n" + "="*50 + "\n")
            lines.append("Keywords:")
            for kw in transcript.keywords.all()[:20]:
                flags = []
                if kw.is_compliance_keyword:
                    flags.append("COMPLIANCE")
                if kw.is_risk_indicator:
                    flags.append("RISK")
                flag_str = f" [{', '.join(flags)}]" if flags else ""
                lines.append(f"  - {kw.keyword} ({kw.frequency}){flag_str}")
        
        # Create response
        content = "\n".join(lines)
        response = HttpResponse(content, content_type='text/plain; charset=utf-8')
        filename = f"{transcript.unique_id}.txt" if transcript.unique_id else f"transcript_{transcript_id}.txt"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response

