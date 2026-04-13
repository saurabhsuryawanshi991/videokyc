"""
Recording Streaming Views for VideoKYC
"""
import os
import hashlib
import mimetypes
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.http import FileResponse, StreamingHttpResponse, HttpResponse
from django.utils import timezone

from .models import SessionRecording, RecordingAccessLog
from .serializers import SessionRecordingSerializer, RecordingHashVerifySerializer
from users.permissions import CanViewRecordings
from audit.utils import log_audit


class RecordingStreamView(views.APIView):
    """Stream recording for playback"""
    permission_classes = [IsAuthenticated, CanViewRecordings]

    def get(self, request, recording_id):
        recording = get_object_or_404(SessionRecording, id=recording_id)
        
        if not os.path.exists(recording.file_path):
            return Response({
                'success': False,
                'message': 'Recording file not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Log access
        RecordingAccessLog.objects.create(
            recording=recording,
            accessed_by=request.user,
            access_type='STREAM',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        recording.increment_access(request.user)
        
        # Get file info
        file_size = os.path.getsize(recording.file_path)
        content_type, _ = mimetypes.guess_type(recording.file_path)
        content_type = content_type or 'video/webm'
        
        # Handle range requests for video seeking
        range_header = request.META.get('HTTP_RANGE', '').strip()
        
        if range_header:
            return self.handle_range_request(
                recording.file_path, file_size, content_type, range_header
            )
        
        # Full file response
        response = FileResponse(
            open(recording.file_path, 'rb'),
            content_type=content_type
        )
        response['Content-Length'] = file_size
        response['Accept-Ranges'] = 'bytes'
        
        log_audit(
            request=request,
            action='RECORDING_STREAMED',
            user=request.user,
            session=recording.session,
            metadata={'recording_id': str(recording.id)}
        )
        
        return response

    def handle_range_request(self, file_path, file_size, content_type, range_header):
        """Handle HTTP range request for video seeking"""
        try:
            range_match = range_header.replace('bytes=', '').split('-')
            start = int(range_match[0]) if range_match[0] else 0
            end = int(range_match[1]) if range_match[1] else file_size - 1
            
            if start >= file_size:
                return HttpResponse(status=416)  # Range Not Satisfiable
            
            end = min(end, file_size - 1)
            length = end - start + 1
            
            def file_iterator():
                with open(file_path, 'rb') as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk_size = min(8192, remaining)
                        data = f.read(chunk_size)
                        if not data:
                            break
                        remaining -= len(data)
                        yield data
            
            response = StreamingHttpResponse(
                file_iterator(),
                status=206,
                content_type=content_type
            )
            response['Content-Length'] = length
            response['Content-Range'] = f'bytes {start}-{end}/{file_size}'
            response['Accept-Ranges'] = 'bytes'
            
            return response
            
        except (ValueError, IndexError):
            return HttpResponse(status=400)


class RecordingHashVerifyView(views.APIView):
    """Verify recording integrity via hash"""
    permission_classes = [IsAuthenticated, CanViewRecordings]

    def post(self, request):
        serializer = RecordingHashVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        recording = get_object_or_404(
            SessionRecording,
            id=serializer.validated_data['recording_id']
        )
        
        if not os.path.exists(recording.file_path):
            return Response({
                'success': False,
                'message': 'Recording file not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Calculate current hash
        current_hash = hashlib.sha256()
        with open(recording.file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                current_hash.update(chunk)
        
        current_hash_hex = current_hash.hexdigest()
        
        # Compare with stored hash
        hash_matches = current_hash_hex == recording.file_hash_sha256
        
        # Check against expected hash if provided
        expected_hash = serializer.validated_data.get('expected_hash')
        if expected_hash:
            hash_matches = hash_matches and (current_hash_hex == expected_hash)
        
        log_audit(
            request=request,
            action='RECORDING_HASH_VERIFIED',
            user=request.user,
            session=recording.session,
            metadata={
                'recording_id': str(recording.id),
                'hash_matches': hash_matches
            }
        )
        
        return Response({
            'success': True,
            'recording_id': str(recording.id),
            'stored_hash': recording.file_hash_sha256,
            'current_hash': current_hash_hex,
            'hash_matches': hash_matches,
            'integrity_verified': hash_matches
        })


class RecordingAccessLogsView(views.APIView):
    """Get access logs for a recording"""
    permission_classes = [IsAuthenticated, CanViewRecordings]

    def get(self, request, recording_id):
        recording = get_object_or_404(SessionRecording, id=recording_id)
        
        logs = RecordingAccessLog.objects.filter(
            recording=recording
        ).select_related('accessed_by')[:100]
        
        from .serializers import RecordingAccessLogSerializer
        return Response({
            'success': True,
            'recording_id': str(recording.id),
            'access_logs': RecordingAccessLogSerializer(logs, many=True).data
        })


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')

