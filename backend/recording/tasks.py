"""
Celery Tasks for Recording
"""
import os
import hashlib
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger('videokyc')


@shared_task
def assemble_recording(recording_id: str):
    """
    Assemble recording from chunks.
    """
    from .models import SessionRecording, RecordingChunk, RecordingStatus
    
    try:
        recording = SessionRecording.objects.get(id=recording_id)
        chunks = RecordingChunk.objects.filter(recording=recording).order_by('chunk_number')
        
        if not chunks.exists():
            logger.error(f"No chunks found for recording {recording_id}")
            recording.status = RecordingStatus.FAILED
            recording.save()
            return {'success': False, 'error': 'No chunks found'}
        
        recording.status = RecordingStatus.PROCESSING
        recording.save()
        
        # Assemble chunks
        file_hash = hashlib.sha256()
        file_size = 0
        
        with open(recording.file_path, 'wb') as output_file:
            for chunk in chunks:
                if not os.path.exists(chunk.file_path):
                    raise FileNotFoundError(f"Chunk file not found: {chunk.file_path}")
                
                with open(chunk.file_path, 'rb') as chunk_file:
                    data = chunk_file.read()
                    output_file.write(data)
                    file_hash.update(data)
                    file_size += len(data)
        
        # Update recording
        recording.file_size = file_size
        recording.file_hash_sha256 = file_hash.hexdigest()
        recording.status = RecordingStatus.COMPLETED
        recording.ended_at = timezone.now()
        recording.save()
        
        # Clean up chunks
        for chunk in chunks:
            if os.path.exists(chunk.file_path):
                os.remove(chunk.file_path)
            chunk.delete()
        
        logger.info(f"Recording {recording_id} assembled successfully - Starting transcription...")
        
        # Automatically trigger transcription after recording is complete
        try:
            from transcript.tasks import process_transcript
            # Create transcript entry first
            from transcript.models import SessionTranscript, TranscriptStatus
            from sessions.models import Session
            
            # Get session from recording
            if recording.session:
                transcript = SessionTranscript.objects.create(
                    session=recording.session,
                    recording=recording,
                    primary_language='en',
                    model_used='whisper-small',
                    status=TranscriptStatus.PENDING
                )
                logger.info(f"Created transcript entry: {transcript.id} - Processing with Whisper...")
                
                # Try to use Celery, fallback to sync if not available
                try:
                    process_transcript.delay(str(transcript.id))
                    logger.info(f"Transcript processing task queued for recording {recording_id}")
                except Exception as celery_err:
                    # Celery not available, run synchronously
                    logger.warning(f"Celery not available, running transcription synchronously...")
                    process_transcript(str(transcript.id))
            else:
                logger.warning(f"No session found for recording {recording_id} - Transcript not created")
        except Exception as e:
            logger.error(f"Failed to trigger transcription: {str(e)}")
        
        return {'success': True, 'recording_id': recording_id}
        
    except SessionRecording.DoesNotExist:
        logger.error(f"Recording {recording_id} not found")
        return {'success': False, 'error': 'Recording not found'}
    except Exception as e:
        logger.error(f"Assembly failed for recording {recording_id}: {str(e)}")
        try:
            recording.status = RecordingStatus.FAILED
            recording.save()
        except:
            pass
        return {'success': False, 'error': str(e)}


@shared_task
def archive_old_recordings():
    """
    Archive recordings older than 1 year to cold storage.
    Maintains 10-year retention as per RBI.
    """
    from .models import SessionRecording, RecordingStatus
    from django.conf import settings
    
    archive_threshold = timezone.now() - timedelta(days=365)
    
    recordings_to_archive = SessionRecording.objects.filter(
        status=RecordingStatus.COMPLETED,
        is_archived=False,
        created_at__lt=archive_threshold
    )
    
    archived_count = 0
    
    for recording in recordings_to_archive:
        try:
            # Create archive path
            archive_dir = os.path.join(
                settings.MEDIA_ROOT, 'archive', 
                str(recording.session.customer_id),
                recording.created_at.strftime('%Y')
            )
            os.makedirs(archive_dir, exist_ok=True)
            
            archive_path = os.path.join(
                archive_dir,
                f"{recording.id}.webm"
            )
            
            # Move file to archive
            if os.path.exists(recording.file_path):
                os.rename(recording.file_path, archive_path)
                
                recording.archive_storage_path = archive_path
                recording.is_archived = True
                recording.archived_at = timezone.now()
                recording.status = RecordingStatus.ARCHIVED
                recording.save()
                
                archived_count += 1
                
        except Exception as e:
            logger.error(f"Failed to archive recording {recording.id}: {str(e)}")
    
    logger.info(f"Archived {archived_count} recordings")
    return {'archived_count': archived_count}


@shared_task
def verify_recording_integrity(recording_id: str):
    """
    Verify recording file integrity.
    """
    from .models import SessionRecording
    
    try:
        recording = SessionRecording.objects.get(id=recording_id)
        
        file_path = recording.archive_storage_path or recording.file_path
        
        if not os.path.exists(file_path):
            logger.error(f"Recording file not found: {file_path}")
            return {'success': False, 'error': 'File not found'}
        
        # Calculate hash
        current_hash = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                current_hash.update(chunk)
        
        hash_matches = current_hash.hexdigest() == recording.file_hash_sha256
        
        logger.info(f"Integrity check for {recording_id}: {'PASS' if hash_matches else 'FAIL'}")
        return {
            'success': True,
            'recording_id': recording_id,
            'integrity_verified': hash_matches
        }
        
    except SessionRecording.DoesNotExist:
        return {'success': False, 'error': 'Recording not found'}

