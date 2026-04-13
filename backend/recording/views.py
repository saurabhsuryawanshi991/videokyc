import os
import hashlib
import logging
from rest_framework import views, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings
from django.db import connection, reset_queries

from .models import SessionRecording, RecordingChunk, RecordingStatus
from .serializers import (
    SessionRecordingSerializer, RecordingUploadSerializer,
    ChunkUploadSerializer
)
from sessions.models import Session, SessionActionLog
from users.permissions import IsBankUser
from audit.utils import log_audit

logger = logging.getLogger('videokyc')


class RecordingUploadView(views.APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = RecordingUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = get_object_or_404(Session, id=serializer.validated_data['session_id'])
        recording_file = serializer.validated_data['recording_file']

        recording = SessionRecording(
            status=RecordingStatus.COMPLETED,
            started_at=serializer.validated_data.get('started_at'),
            ended_at=serializer.validated_data.get('ended_at'),
            session=session
        )

        from django.db import connection, reset_queries
        reset_queries()

        try:
            recording.save()
        except Exception as e:
            logger.error(f"\n!!! SAVE FAILED: {e} !!!", exc_info=True)
            for query in connection.queries:
                sql = query.get('sql', '').lower()
                if 'session_recordings' in sql:
                    logger.error("\n--- FAILED SQL QUERY ---")
                    logger.error(f"SQL: {query.get('sql')}")
                    if 'params' in query:
                        logger.error(f"PARAMS: {query['params']}")
                    logger.error(f"TIME: {query.get('time')}")
                    logger.error("------------------------\n")
            raise e

        upload_dir = os.path.join(settings.MEDIA_ROOT, 'recording')
        os.makedirs(upload_dir, exist_ok=True)
        file_name = f"{recording.unique_id}.webm"
        file_path = os.path.join(upload_dir, file_name)

        file_hash = hashlib.sha256()
        file_size = 0
        with open(file_path, 'wb+') as destination:
            for chunk in recording_file.chunks():
                destination.write(chunk)
                file_hash.update(chunk)
                file_size += len(chunk)

        recording.file_path = file_path
        recording.file_size = file_size
        recording.file_hash_sha256 = file_hash.hexdigest()

        try:
            recording.save()
        except Exception as e:
            logger.error(f"\n!!! SAVE FAILED on file update: {e} !!!", exc_info=True)
            for query in connection.queries:
                sql = query.get('sql', '').lower()
                if 'session_recordings' in sql:
                    logger.error("\n--- FAILED SQL QUERY ---")
                    logger.error(f"SQL: {query.get('sql')}")
                    if 'params' in query:
                        logger.error(f"PARAMS: {query['params']}")
                    logger.error(f"TIME: {query.get('time')}")
                    logger.error("------------------------\n")
            raise e

        log_audit(
            request=request,
            action='RECORDING_UPLOADED',
            user=request.user,
            session=session,
            metadata={
                'recording_id': str(recording.id),
                'file_size': file_size,
                'file_hash': recording.file_hash_sha256
            }
        )
        
        # Update session recording_captured flag
        session.recording_captured = True
        session.save(update_fields=['recording_captured'])
        
        # Create action log for recording capture
        try:
            SessionActionLog.objects.create(
                session=session,
                action='RECORDING_CAPTURED',
                description=f'Video recording captured - {file_size_formatted}',
                metadata={
                    'recording_id': str(recording.id),
                    'file_size': file_size,
                    'file_hash': recording.file_hash_sha256
                }
            )
        except Exception as e:
            logger.error(f"Failed to create action log: {str(e)}")
        
        try:
            from transcript.tasks import process_transcript
            from transcript.models import SessionTranscript, TranscriptStatus
            transcript = SessionTranscript.objects.create(
                session=session,
                recording=recording,
                primary_language='en',
                model_used='whisper-small',
                status=TranscriptStatus.PENDING
            )
            try:
                process_transcript.delay(str(transcript.id))
            except Exception:
                process_transcript(str(transcript.id))
        except Exception as e:
            logger.error(f"Failed to trigger transcription: {str(e)}", exc_info=True)

        return Response({
            'success': True,
            'message': 'Recording uploaded successfully',
            'recording': SessionRecordingSerializer(recording).data
        }, status=201)


class AudioUploadView(views.APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        session_id = request.data.get('session_id')
        if not session_id:
            return Response({'error': 'session_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        audio_file = request.FILES.get('audio_file')
        if not audio_file:
            return Response({'error': 'audio_file is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        session = get_object_or_404(Session, id=session_id)
        customer = session.customer
        customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
        
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'audio')
        os.makedirs(upload_dir, exist_ok=True)
        file_name = f"{session.pk.hex}_{customer_name}.webm"
        file_path = os.path.join(upload_dir, file_name)
        
        with open(file_path, 'wb+') as destination:
            for chunk in audio_file.chunks():
                destination.write(chunk)
        
        return Response({
            'success': True,
            'message': 'Audio recording uploaded successfully',
            'file_path': file_path,
            'file_name': file_name
        }, status=status.HTTP_201_CREATED)


class ChunkUploadView(views.APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = ChunkUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(Session, id=serializer.validated_data['session_id'])
        
        recording_id = serializer.validated_data.get('recording_id')
        chunk_number = serializer.validated_data['chunk_number']
        total_chunks = serializer.validated_data['total_chunks']
        chunk_file = serializer.validated_data['chunk_file']
        is_last_chunk = serializer.validated_data['is_last_chunk']
        
        if recording_id:
            recording = get_object_or_404(SessionRecording, id=recording_id)
        else:
            recording = SessionRecording(
                status=RecordingStatus.RECORDING,
                total_chunks=total_chunks,
                started_at=timezone.now(),
                session=session
            )
            recording.save()
            
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'recording', str(session.id))
            os.makedirs(upload_dir, exist_ok=True)
            file_name = f"{recording.unique_id}.webm"
            recording.file_path = os.path.join(upload_dir, file_name)
            recording.save()
        
        chunk_dir = os.path.join(settings.MEDIA_ROOT, 'recording', str(session.id), 'chunks')
        os.makedirs(chunk_dir, exist_ok=True)
        chunk_path = os.path.join(chunk_dir, f"chunk_{chunk_number:04d}")
        
        chunk_hash = hashlib.sha256()
        chunk_size = 0
        with open(chunk_path, 'wb+') as destination:
            for data in chunk_file.chunks():
                destination.write(data)
                chunk_hash.update(data)
                chunk_size += len(data)
        
        RecordingChunk.objects.create(
            recording=recording,
            chunk_number=chunk_number,
            chunk_size=chunk_size,
            chunk_hash=chunk_hash.hexdigest(),
            file_path=chunk_path
        )
        
        recording.chunks_received += 1
        recording.save()
        
        if is_last_chunk:
            try:
                from .tasks import assemble_recording
                assemble_recording.delay(str(recording.id))
            except Exception as e:
                logger.warning(f"Recording assembly requires manual processing: {str(e)}")
        
        return Response({
            'success': True,
            'recording_id': str(recording.id),
            'chunk_number': chunk_number,
            'chunks_received': recording.chunks_received,
            'total_chunks': total_chunks
        })


class RecordingListView(generics.ListAPIView):
    serializer_class = SessionRecordingSerializer
    permission_classes = [IsAuthenticated, IsBankUser]

    def get_queryset(self):
        session_id = self.kwargs.get('session_id')
        return SessionRecording.objects.filter(session_id=session_id)