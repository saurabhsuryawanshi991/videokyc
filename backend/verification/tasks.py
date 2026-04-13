"""
Celery Tasks for Verification
"""
from celery import shared_task
import logging

logger = logging.getLogger('videokyc')


@shared_task
def process_id_ocr(verification_id: str):
    """
    Process OCR for uploaded ID document.
    Extracts information and validates ID number.
    """
    from .models import IDVerification
    from .ocr_service import extract_id_info
    from django.utils import timezone
    
    try:
        verification = IDVerification.objects.get(id=verification_id)
        
        # Extract info using OCR
        ocr_result = extract_id_info(
            verification.document_image_path,
            verification.id_type
        )
        
        if ocr_result.get('success'):
            verification.ocr_raw_text = ocr_result.get('raw_text', '')
            verification.extracted_name = ocr_result.get('extracted_name')
            verification.extracted_id_number = ocr_result.get('extracted_id_number')
            verification.extracted_dob = ocr_result.get('extracted_dob')
            verification.ocr_confidence = ocr_result.get('confidence', 0.0)
            verification.id_number_valid = ocr_result.get('id_number_valid', False)
            verification.id_format_valid = ocr_result.get('id_format_valid', False)
            
            # Auto-verify if high confidence and valid ID
            if verification.ocr_confidence >= 0.8 and verification.id_number_valid:
                verification.is_verified = True
                verification.verified_at = timezone.now()
                
                # Update session
                verification.session.id_verified = True
                verification.session.save()
        else:
            verification.verification_errors = [ocr_result.get('error', 'OCR failed')]
        
        verification.save()
        
        logger.info(f"OCR processed for verification {verification_id}")
        return {'success': True, 'verification_id': verification_id}
        
    except IDVerification.DoesNotExist:
        logger.error(f"Verification {verification_id} not found")
        return {'success': False, 'error': 'Verification not found'}
    except Exception as e:
        logger.error(f"OCR processing failed: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def process_face_match(verification_id: str, live_capture_path: str):
    """
    Process face match between ID document and live capture.
    """
    from .models import IDVerification
    from .face_match_service import compare_faces
    from django.conf import settings
    
    try:
        verification = IDVerification.objects.get(id=verification_id)
        
        # Compare faces
        match_result = compare_faces(
            verification.document_image_path,
            live_capture_path
        )
        
        if match_result.get('success'):
            verification.live_capture_path = live_capture_path
            verification.face_match_score = match_result.get('score', 0.0)
            
            threshold = settings.VIDEOKYC_SETTINGS.get('FACE_MATCH_THRESHOLD', 0.6)
            verification.face_matched = verification.face_match_score >= threshold
            
            # Update session
            verification.session.face_matched = verification.face_matched
            verification.session.save()
        else:
            verification.verification_errors.append(match_result.get('error', 'Face match failed'))
        
        verification.save()
        
        logger.info(f"Face match processed for verification {verification_id}")
        return {
            'success': True,
            'verification_id': verification_id,
            'face_matched': verification.face_matched
        }
        
    except IDVerification.DoesNotExist:
        logger.error(f"Verification {verification_id} not found")
        return {'success': False, 'error': 'Verification not found'}
    except Exception as e:
        logger.error(f"Face match processing failed: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def verify_all_movements(session_id: str):
    """
    Check if all required movements are verified for a session.
    """
    from .models import MovementLog
    from sessions.models import Session
    
    try:
        session = Session.objects.get(id=session_id)
        
        # Count verified movements - use session_id with .hex for UUID format compatibility
        verified_count = MovementLog.objects.filter(
            session_id=session.pk.hex,
            detected=True
        ).count()
        
        # Require at least 3 movements
        if verified_count >= 3:
            session.movement_verified = True
            session.save()
            
            logger.info(f"Movement verification complete for session {session_id}")
            return {'success': True, 'movement_verified': True}
        
        return {'success': True, 'movement_verified': False, 'verified_count': verified_count}
        
    except Session.DoesNotExist:
        logger.error(f"Session {session_id} not found")
        return {'success': False, 'error': 'Session not found'}

