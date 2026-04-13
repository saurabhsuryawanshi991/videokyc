"""
Celery Tasks for Transcript Processing
"""
import os
from celery import shared_task
from django.utils import timezone
import logging

logger = logging.getLogger('videokyc')


@shared_task
def process_transcript(transcript_id: str):
    """
    Process transcript for a recording.
    Uses Whisper for speech-to-text conversion.
    """
    from .models import SessionTranscript, TranscriptSegment, TranscriptKeyword, TranscriptStatus
    from .whisper_service import (
        transcribe_audio, extract_audio_from_video,
        identify_speakers, extract_keywords
    )
    from recording.models import SessionRecording
    from django.conf import settings
    
    logger.info(f"=== Starting transcript processing for ID: {transcript_id} ===")
    
    try:
        transcript = SessionTranscript.objects.get(id=transcript_id)
        logger.info(f"Found transcript record: {transcript.id}, status: {transcript.status}")
        
        transcript.status = TranscriptStatus.PROCESSING
        transcript.save()
        
        # Get recording file
        audio_path = None
        
        # First, check if there's a separate audio file in media/audio/
        if transcript.session_id:
            session = transcript.session
            customer = session.customer
            customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
            audio_filename = f"{session.pk.hex}_{customer_name}.webm"
            audio_dir = os.path.join(settings.MEDIA_ROOT, 'audio')
            audio_path = os.path.join(audio_dir, audio_filename)
            
            if os.path.exists(audio_path):
                logger.info(f"Found separate audio file: {audio_path}")
            else:
                logger.info(f"No separate audio file found at: {audio_path}")
                audio_path = None
        
        # If no separate audio file, use video recording
        if not audio_path:
            if transcript.recording_id:
                recording = SessionRecording.objects.get(id=transcript.recording_id)
                video_path = recording.file_path
            else:
                # Get latest recording for session
                recording = SessionRecording.objects.filter(
                    session=transcript.session,
                    status='COMPLETED'
                ).order_by('-created_at').first()
                
                if not recording:
                    raise ValueError("No recording found for session")
                
                video_path = recording.file_path
                transcript.recording = recording
            
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Recording file not found: {video_path}")
            
            audio_path = video_path
        
        # If using video file, extract audio
        if audio_path.endswith(('.webm', '.mp4', '.mkv')) and not audio_path.startswith(os.path.join(settings.MEDIA_ROOT, 'audio')):
            temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            extracted_audio_path = os.path.join(temp_dir, f"{transcript_id}.wav")
            
            extracted = extract_audio_from_video(audio_path, extracted_audio_path)
            if extracted:
                audio_path = extracted_audio_path
            else:
                logger.warning("Audio extraction failed, using video directly")
        
        # Transcribe
        model_size = transcript.model_used.replace('whisper-', '')
        logger.info(f"Starting Whisper transcription with model: {transcript.model_used}, size: {model_size}")
        result = transcribe_audio(
            audio_path,
            language=transcript.primary_language,
            model_size=model_size
        )
        
        if not result.get('success'):
            raise ValueError(result.get('error', 'Transcription failed'))
        
        logger.info(f"Whisper transcription completed, word count: {result.get('word_count', 0)}")
        
        # Update transcript
        transcript.full_text = result['full_text']
        transcript.word_count = result['word_count']
        transcript.confidence_score = sum(
            s.get('confidence', 0) for s in result['segments']
        ) / len(result['segments']) if result['segments'] else 0
        transcript.processing_time_seconds = result['processing_time_seconds']
        transcript.detected_languages = [result['language']]
        
        # Save transcript to file in media/transcript/
        transcript_dir = os.path.join(settings.MEDIA_ROOT, 'transcript')
        os.makedirs(transcript_dir, exist_ok=True)
        
        # Use unique_id for filename
        transcript_filename = f"{transcript.unique_id}.txt" if transcript.unique_id else f"{transcript.id}.txt"
        transcript_path = os.path.join(transcript_dir, transcript_filename)
        
        # Write transcript to file
        with open(transcript_path, 'w', encoding='utf-8') as f:
            f.write(result['full_text'])
        
        logger.info(f"Transcript saved to file: {transcript_path}")
        
        # Identify speakers
        segments_with_speakers = identify_speakers(result['segments'])
        
        # Create segments
        for seg_data in segments_with_speakers:
            TranscriptSegment.objects.create(
                transcript=transcript,
                segment_number=seg_data['segment_number'],
                text=seg_data['text'],
                start_time=seg_data['start_time'],
                end_time=seg_data['end_time'],
                speaker=seg_data.get('speaker'),
                speaker_confidence=seg_data.get('speaker_confidence'),
                confidence=seg_data.get('confidence'),
                language=result['language'],
                words=seg_data.get('words', [])
            )
        
        # Extract and save keywords
        keywords = extract_keywords(result['full_text'], result['language'])
        for kw_data in keywords[:100]:  # Limit to top 100
            TranscriptKeyword.objects.create(
                transcript=transcript,
                keyword=kw_data['keyword'],
                frequency=kw_data['frequency'],
                importance_score=kw_data['importance_score'],
                is_compliance_keyword=kw_data['is_compliance_keyword'],
                is_risk_indicator=kw_data['is_risk_indicator']
            )
        
        transcript.status = TranscriptStatus.COMPLETED
        transcript.completed_at = timezone.now()
        transcript.save()
        
        # Cleanup temp audio
        if audio_path != video_path and os.path.exists(audio_path):
            os.remove(audio_path)
        
        logger.info(f"Transcript {transcript_id} processed successfully")
        return {'success': True, 'transcript_id': transcript_id}
        
    except SessionTranscript.DoesNotExist:
        logger.error(f"Transcript {transcript_id} not found")
        return {'success': False, 'error': 'Transcript not found'}
    except Exception as e:
        logger.error(f"Transcript processing failed: {str(e)}")
        try:
            transcript.status = TranscriptStatus.FAILED
            transcript.error_message = str(e)
            transcript.retry_count += 1
            transcript.save()
        except:
            pass
        return {'success': False, 'error': str(e)}


@shared_task
def retry_failed_transcripts():
    """
    Retry failed transcripts with retry_count < 3.
    """
    from .models import SessionTranscript, TranscriptStatus
    
    failed = SessionTranscript.objects.filter(
        status=TranscriptStatus.FAILED,
        retry_count__lt=3
    )
    
    retried_count = 0
    for transcript in failed:
        process_transcript.delay(str(transcript.id))
        retried_count += 1
    
    logger.info(f"Retried {retried_count} failed transcripts")
    return {'retried_count': retried_count}


@shared_task
def analyze_transcript_compliance(transcript_id: str):
    """
    Analyze transcript for RBI compliance indicators.
    """
    from .models import SessionTranscript, TranscriptStatus
    
    try:
        transcript = SessionTranscript.objects.get(id=transcript_id)
        
        if transcript.status != TranscriptStatus.COMPLETED:
            return {'success': False, 'error': 'Transcript not completed'}
        
        # Required phrases for RBI compliance
        required_phrases = [
            'consent', 'agree', 'authorize', 'verify', 'confirm',
            'identity', 'document', 'terms'
        ]
        
        text_lower = transcript.full_text.lower() if transcript.full_text else ''
        
        found_phrases = []
        missing_phrases = []
        
        for phrase in required_phrases:
            if phrase in text_lower:
                found_phrases.append(phrase)
            else:
                missing_phrases.append(phrase)
        
        compliance_score = len(found_phrases) / len(required_phrases) * 100
        
        return {
            'success': True,
            'transcript_id': transcript_id,
            'compliance_score': compliance_score,
            'found_phrases': found_phrases,
            'missing_phrases': missing_phrases
        }
        
    except SessionTranscript.DoesNotExist:
        return {'success': False, 'error': 'Transcript not found'}

