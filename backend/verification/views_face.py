"""
Face Match Views for VideoKYC
"""
import hashlib
import os
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings

from .models import IDVerification, SessionPhoto, PhotoType
from .serializers import IDVerificationSerializer, FaceMatchSerializer, VerificationSummarySerializer, PhotoCaptureSerializer
from .face_match_service import compare_faces
from sessions.models import Session, SessionActionLog
from audit.utils import log_audit
import logging
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


class FaceMatchView(views.APIView):
    """Compare live capture with ID document face"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = FaceMatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(
            Session.objects.select_related('customer'),
            id=serializer.validated_data['session_id']
        )
        
        # Get customer from session
        customer = session.customer
        
        # Find ID verification for this session - get the most recent one
        from .models import IDVerification
        try:
            id_verification = IDVerification.objects.filter(
                session_id=session.pk.hex
            ).first()
            
            if not id_verification:
                return Response({
                    'success': False,
                    'error': 'No ID verification found for this session. Please upload an ID document first.'
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Error finding ID verification: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        live_capture = serializer.validated_data.get('live_capture')
        
        if not live_capture:
            return Response({
                'success': False,
                'error': 'No live capture image provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Save live capture to media/photo folder
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'photo')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename with customer name
        try:
            customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
        except Exception:
            customer_name = "unknown"
        
        file_ext = os.path.splitext(live_capture.name)[1]
        file_name = f"live_{session.id}_{customer_name}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
        file_path = os.path.join(upload_dir, file_name)
        
        # Get file size
        file_size = live_capture.size
        
        with open(file_path, 'wb+') as destination:
            for chunk in live_capture.chunks():
                destination.write(chunk)
        
        # ALWAYS save the photo to SessionPhoto, regardless of face match result
        
        session_photo = None
        try:
            session_photo = SessionPhoto.objects.create(
                session=session,
                customer=customer,
                photo_type='LIVE_CAPTURE',
                file_path=file_path,
                file_size=file_size,
                file_format=file_ext.lstrip('.')
            )
            logger.info(f"Live capture photo saved: {file_path} for session {session.id}, photo_id: {session_photo.id}")
        except Exception as photo_error:
            logger.error(f"Error saving SessionPhoto record: {str(photo_error)}")
        
        # Perform face match
        try:
            match_result = compare_faces(
                id_verification.document_image_path,
                file_path
            )
            
            face_match_score = match_result.get('score', 0.0)
            threshold = settings.VIDEOKYC_SETTINGS.get('FACE_MATCH_THRESHOLD', 0.6)
            face_matched = face_match_score >= threshold
            
            # Update ID verification
            id_verification.live_capture_path = file_path
            id_verification.face_match_score = face_match_score
            id_verification.face_matched = face_matched
            id_verification.save()
            
            # Update session
            session.face_matched = face_matched
            session.face_match_score = face_match_score
            session.photo_captured = True

            from django.db import connection, reset_queries
            reset_queries()

            try:
                session.save()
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
            
            # Create action log for face match
            SessionActionLog.objects.create(
                session=session,
                action='FACE_MATCHED',
                description=f"Face {'matched' if face_matched else 'not matched'} - Score: {face_match_score:.2%}",
                metadata={
                    'face_matched': face_matched,
                    'match_score': face_match_score,
                    'threshold': threshold
                }
            )
            
            log_audit(
                request=request,
                action='FACE_MATCH_COMPLETED',
                user=request.user,
                session=session,
                metadata={
                    'verification_id': str(id_verification.id),
                    'photo_id': str(session_photo.id) if session_photo else None,
                    'match_score': face_match_score,
                    'face_matched': face_matched
                }
            )
            
            return Response({
                'success': True,
                'face_matched': face_matched,
                'match_score': face_match_score,
                'threshold': threshold,
                'photo_id': str(session_photo.id) if session_photo else None,
                'verification': IDVerificationSerializer(id_verification).data
            })
            
        except Exception as e:
            # Even if face match fails, photo was already saved above
            log_audit(
                request=request,
                action='FACE_MATCH_ERROR',
                user=request.user,
                session=session,
                metadata={
                    'photo_id': str(session_photo.id) if session_photo else None,
                    'error': str(e)
                }
            )
            
            return Response({
                'success': False,
                'message': f'Face match failed: {str(e)}',
                'photo_id': str(session_photo.id) if session_photo else None
            }, status=status.HTTP_400_BAD_REQUEST)


class PhotoCaptureView(views.APIView):
    """Capture and save photo to media/photo folder or DMS"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        # Use serializer for validation
        serializer = PhotoCaptureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session_id = serializer.validated_data['session_id']

        session = Session.objects.filter(id=session_id).first()

        photo_type = serializer.validated_data.get('photo_type', 'SELFIE')
        
        # Use select_related to ensure customer is loaded
        session = get_object_or_404(
            Session.objects.select_related('customer'),
            id=session_id
        )
        
        customer = session.customer
        

        # Verify customer exists
        if not customer:
            return Response({
                'success': False,
                'error': 'Session does not have a customer assigned'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        photo = request.FILES.get('photo')
        if not photo:
            return Response({
                'success': False,
                'error': 'No photo provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if customer was imported from CRM and has application_id
        use_dms = customer.imported_from_crm and customer.application_id
        dms_id = None
        
        if use_dms:
            # Upload to DMS instead of local storage
            try:
                from utils.dms_service import DMSService
                
                # Read photo content
                photo_content = photo.read()
                
                # Generate file name
                try:
                    customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
                except Exception:
                    customer_name = "unknown"
                
                file_ext = os.path.splitext(photo.name)[1] or '.jpg'
                file_name = f"{photo_type.lower()}_{customer.application_id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
                
                # Upload to DMS
                if photo_type == 'SELFIE':
                    dms_result = DMSService.upload_selfie(photo_content, file_name, customer.application_id)
                    dms_id = dms_result.get('dms_id')
                    # Save DMS ID to customer
                    customer.dms_selfie_id = dms_id
                    customer.save(update_fields=['dms_selfie_id'])
                elif photo_type == 'PANCARD':
                    dms_result = DMSService.upload_pan_card(photo_content, file_name, customer.application_id)
                    dms_id = dms_result.get('dms_id')
                    # Save DMS ID to customer
                    customer.dms_pan_id = dms_id
                    customer.save(update_fields=['dms_pan_id'])
                
                logger.info(f"Photo uploaded to DMS: {photo_type} -> DMS ID: {dms_id} for customer {customer.email}")
                
                # Still create local record for tracking
                file_size = len(photo_content)
                file_path = f"dms://{dms_id}"
                
            except Exception as dms_error:
                logger.error(f"DMS upload failed, falling back to local storage: {str(dms_error)}")
                use_dms = False
                dms_id = None
        
        if not use_dms:
            # Local storage fallback
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'photo')
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generate unique filename with customer name
            try:
                customer_name = f"{customer.first_name}_{customer.last_name}".replace(' ', '_')
            except Exception:
                customer_name = "unknown"
            
            # Get photo_type from serializer
            photo_type = serializer.validated_data.get('photo_type', 'SELFIE')
            
            file_ext = os.path.splitext(photo.name)[1]
            file_name = f"photo_{session.id}_{customer_name}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
            file_path = os.path.join(upload_dir, file_name)
            
            # Get file size
            file_size = photo.size
            
            with open(file_path, 'wb+') as destination:
                for chunk in photo.chunks():
                    destination.write(chunk)
        
        # Create SessionPhoto database record
        from django.db import connection, reset_queries

        reset_queries()

        try:
            # Debug logging
            logger.info(f"Session ID: {session.id} (type: {type(session.id)})")
            logger.info(f"Customer ID: {customer.id} (type: {type(customer.id)})")
            logger.info(f"Session exists: {Session.objects.filter(id=session.id).exists()}")
            
            # Try passing UUID values directly instead of model objects
            session_photo = SessionPhoto(
                session=session,
                customer=customer,
                photo_type=photo_type,
                file_path=file_path,
                file_size=file_size,
                file_format=file_ext.lstrip('.')
            )
            session_photo.save()

        except Exception as e:

            if connection.queries:
                last_query = connection.queries[-1]

                logger.error("\n--- FAILED SQL QUERY ---")
                logger.error(f"SQL: {last_query.get('sql')}")
                logger.error(f"TIME: {last_query.get('time')}")
                logger.error("------------------------\n")

            logger.error(f"Error creating SessionPhoto record: {str(e)}")

            return Response(
                {
                    "success": False,
                    "error": f"Error saving photo record: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        logger.info(f"Photo captured: {file_path} for session {session.id}, customer {customer.email}, photo_id: {session_photo.id}")
        
        # Update session photo_captured flag
        session.photo_captured = True

        session.current_step = "PAN"

        session.save(update_fields=['photo_captured', 'current_step'])

        channel_layer = get_channel_layer()
        
        async_to_sync(channel_layer.group_send)(
            f"kyc_{session.id}",
            {
                "type": "SESSION_STEP_UPDATED",
                "current_step": "PAN",
                "session": {
                    "photo_captured": True,
                    "current_step": "PAN"
                }
            }
        )
        
        # Create action log for photo capture
        try:
            log = SessionActionLog.objects.create(
                session=session,
                action='PHOTO_CAPTURED',
                description=f'Photo captured: {photo_type} - {file_size} bytes',
                metadata={
                    'photo_id': str(session_photo.id),
                    'photo_type': photo_type,
                    'file_size': file_size
                }
            )
            print(f"ACTION LOG CREATED: {log.id} for session {session.id}")
        except Exception as e:
            print(f"FAILED TO CREATE ACTION LOG: {str(e)}")
            logger.error(f"Failed to create action log: {str(e)}")
        
        # Build response data
        response_data = {
            'success': True,
            'message': 'Photo captured successfully',
            'photo_id': str(session_photo.id),
        }
        
        if use_dms and dms_id:
            response_data['photo_path'] = f"dms://{dms_id}"
            response_data['photo_url'] = f"dms://{dms_id}"
            response_data['dms_id'] = dms_id
            response_data['dms_source'] = True
        else:
            relative_path = f"photo/{file_name}"
            response_data['photo_path'] = relative_path
            response_data['photo_url'] = f"/media/photo/{file_name}"
        
        return Response(response_data)


class VerificationSummaryView(views.APIView):
    """Get complete verification summary for a session"""
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        # Get session with select_related to ensure proper object loading
        session = get_object_or_404(
            Session.objects.select_related('customer', 'bank_officer'),
            id=session_id
        )

        # Get phrase verification stats
        # Use session_id with .hex to ensure UUID format matches database storage
        from .models import PhraseVerification, MovementLog
        phrase_attempts = PhraseVerification.objects.filter(session_id=session.pk.hex).count()
        phrase_verified = session.phrase_verified

        # Get movement stats
        movements = MovementLog.objects.filter(session_id=session.pk.hex)
        movements_completed = movements.filter(detected=True).count()
        movements_total = movements.count()
        # Get list of completed movement types
        completed_movements = list(
            movements.filter(detected=True).values_list('movement_type', flat=True)
        )
        
        # Get ID verification
        id_verified = session.id_verified
        face_matched = session.face_matched
        
        # Determine overall status
        if phrase_verified and session.movement_verified and id_verified and face_matched:
            overall_status = 'COMPLETE'
        elif phrase_verified or session.movement_verified or id_verified:
            overall_status = 'PARTIAL'
        else:
            overall_status = 'PENDING'
        
        summary = {
            'session_id': str(session.id),
            'phrase_verified': phrase_verified,
            'phrase_attempts': phrase_attempts,
            'movement_verified': session.movement_verified,
            'movements_completed': movements_completed,
            'movements_total': movements_total,
            'completed_movements': completed_movements,
            'id_verified': id_verified,
            'face_matched': face_matched,
            'overall_status': overall_status
        }
        
        return Response({
            'success': True,
            'summary': summary
        })


class PANFaceMatchView(views.APIView):
    """Compare selfie with PAN card using external API"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'message': 'session_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Session not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Get the latest selfie photo
        selfie_photo = SessionPhoto.objects.filter(
            session=session,
            photo_type=PhotoType.SELFIE
        ).order_by('-created_at').first()
        
        if not selfie_photo:
            return Response({
                'success': False,
                'message': 'No selfie photo found for this session. Please capture a selfie first.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the PAN card photo
        pan_photo = SessionPhoto.objects.filter(
            session=session,
            photo_type=PhotoType.PANCARD
        ).order_by('-created_at').first()
        
        if not pan_photo:
            return Response({
                'success': False,
                'message': 'No PAN card photo found for this session. Please upload PAN card first.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Call the external face match API
        try:
            from .pan_face_match_service import get_pan_face_match_service
            pan_service = get_pan_face_match_service()
            
            result = pan_service.compare_faces(
                selfie_file_path=selfie_photo.file_path,
                pan_file_path=pan_photo.file_path
            )
            
            if result:
                # Update session with face match result
                # Parse the result - assuming API returns match_score or similar
                match_score = result.get('match_score') or result.get('score') or result.get('similarity', 0)
                face_matched = result.get('matched') or result.get('is_match') or match_score >= 0.6
                
                session.face_matched = face_matched
                session.face_match_score = match_score
                session.save()
                
                return Response({
                    'success': True,
                    'face_matched': face_matched,
                    'match_score': match_score,
                    'api_response': result
                })
            else:
                return Response({
                    'success': False,
                    'message': 'Face match API call failed'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            logger.error(f"PAN face match error: {str(e)}")
            return Response({
                'success': False,
                'message': f'Error during face match: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PublicPANFaceMatchView(views.APIView):
    """Compare selfie with PAN card using external API (Public - no auth required)"""
    permission_classes = []

    def post(self, request):
        # Get access token from header or data
        access_token = request.headers.get('X-Session-Token') or request.data.get('access_token')
        
        if not access_token:
            return Response({
                'success': False,
                'message': 'Access token required'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Verify token
        from sessions.models import SessionOTP
        session = SessionOTP.verify_access_token(access_token)
        
        if not session:
            return Response({
                'success': False,
                'message': 'Invalid or expired access token'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Get the latest selfie photo
        selfie_photo = SessionPhoto.objects.filter(
            session=session,
            photo_type=PhotoType.SELFIE
        ).order_by('-created_at').first()
        
        if not selfie_photo:
            return Response({
                'success': False,
                'message': 'No selfie photo found for this session. Please capture a selfie first.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the PAN card photo
        pan_photo = SessionPhoto.objects.filter(
            session=session,
            photo_type=PhotoType.PANCARD
        ).order_by('-created_at').first()
        
        if not pan_photo:
            return Response({
                'success': False,
                'message': 'No PAN card photo found for this session. Please upload PAN card first.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Call the external face match API
        try:
            from .pan_face_match_service import get_pan_face_match_service
            pan_service = get_pan_face_match_service()
            
            result = pan_service.compare_faces(
                selfie_file_path=selfie_photo.file_path,
                pan_file_path=pan_photo.file_path
            )
            
            if result:
                # Parse the result - assuming API returns match_score or similar
                match_score = result.get('match_score') or result.get('score') or result.get('similarity', 0)
                face_matched = result.get('matched') or result.get('is_match') or match_score >= 0.6
                
                session.face_matched = face_matched
                session.face_match_score = match_score
                session.save()
                
                return Response({
                    'success': True,
                    'face_matched': face_matched,
                    'match_score': match_score,
                    'api_response': result
                })
            else:
                return Response({
                    'success': False,
                    'message': 'Face match API call failed'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            logger.error(f"Public PAN face match error: {str(e)}")
            return Response({
                'success': False,
                'message': f'Error during face match: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PANExtractAndMatchView(views.APIView):
    """
    Extract PAN card data and match with selfie using external CRM API
    This endpoint:
    1. Extracts PAN data (including photo) from the PAN card image
    2. Compares the extracted photo with the selfie
    3. Returns the match score
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'message': 'session_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            session = Session.objects.select_related('customer').get(id=session_id)
        except Session.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Session not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        customer = session.customer
        selfie_file_path = None
        pan_file_path = None
        selfie_content = None
        pan_content = None
        
        # Check if customer has DMS IDs for selfie and PAN
        use_dms = customer.imported_from_crm and customer.application_id and (customer.dms_selfie_id or customer.dms_pan_id)
        

        if use_dms:

            # Download images from DMS
            try:
                from utils.dms_service import DMSService
                
                # Download selfie from DMS if available
                if customer.dms_selfie_id:
                    selfie_content, _ = DMSService.download_document(customer.dms_selfie_id)
                    logger.info(f"Downloaded selfie from DMS: {customer.dms_selfie_id}")
                
                # Download PAN from DMS if available
                if customer.dms_pan_id:
                    pan_content, _ = DMSService.download_document(customer.dms_pan_id)
                    logger.info(f"Downloaded PAN from DMS: {customer.dms_pan_id}")

                import base64
                selfie_base64 = base64.b64encode(selfie_content).decode('utf-8')
                pan_base64 = base64.b64encode(pan_content).decode('utf-8')
                
                from .pan_extraction_match_service import get_pan_extraction_match_service
                pan_service_match = get_pan_extraction_match_service()

                result = pan_service_match.extract_and_match_base64(
                    pan_base64=pan_base64,
                    selfie_base64=selfie_base64
                )


                if result:
                    # Extract relevant data from the response
                    pan_data = result.get('pan_data', {})
                    match_percentage = result.get('match_percentage', 0)
                    
                    # Determine if matched based on threshold
                    threshold = settings.VIDEOKYC_SETTINGS.get('FACE_MATCH_THRESHOLD', 0.6)
                    face_matched = match_percentage >= (threshold * 100)  # Convert threshold to percentage
                    
                    # Update session with face match result
                    session.face_matched = face_matched
                    session.face_match_score = match_percentage / 100.0  # Convert to 0-1 scale
                    
                    session.current_step = "MOVEMENT"

                    session.save()

                    channel_layer = get_channel_layer()
                    
                    async_to_sync(channel_layer.group_send)(
                        f"kyc_{session.id}",
                        {
                            "type": "SESSION_STEP_UPDATED",
                            "current_step": "MOVEMENT",
                            "session": {
                                "FACE": True,
                                "current_step": "MOVEMENT"
                            }
                        }
                    )        
                    
                    # Log the audit
                    log_audit(
                        request=request,
                        action='PAN_EXTRACT_AND_MATCH',
                        user=request.user,
                        session=session,
                        metadata={
                            'pan_number': pan_data.get('PAN_NUMBER'),
                            'name': pan_data.get('NAME'),
                            'match_percentage': match_percentage,
                            'face_matched': face_matched
                        }
                    )
                    
                    # Create action log for PAN face match
                    try:
                        SessionActionLog.objects.create(
                            session=session,
                            action='PAN_FACE_MATCHED',
                            description=f'PAN face match result: {"Matched" if face_matched else "Not matched"} - Score: {match_percentage:.2f}%',
                            metadata={
                                'pan_number': pan_data.get('PAN_NUMBER'),
                                'name': pan_data.get('NAME'),
                                'match_percentage': match_percentage,
                                'face_matched': face_matched
                            }
                        )
                    except Exception as log_e:
                        logger.error(f"Failed to create action log: {str(log_e)}")
                    
                    return Response({
                        'success': True,
                        'face_matched': face_matched,
                        'match_percentage': match_percentage,
                        'pan_data': {
                            'pan_number': pan_data.get('PAN_NUMBER'),
                            'name': pan_data.get('NAME'),
                            'fathers_name': pan_data.get('FATHERS_NAME'),
                            'dob': pan_data.get('DOB'),
                            'first_name': pan_data.get('FIRST_NAME'),
                            'middle_name': pan_data.get('MIDDLE_NAME'),
                            'last_name': pan_data.get('LAST_NAME'),
                            'birth_year': pan_data.get('BIRTH_YEAR'),
                            'birth_month': pan_data.get('BIRTH_MONTH'),
                            'birth_day': pan_data.get('BIRTH_DAY'),
                            'type_of_pan': pan_data.get('TYPE_OF_PAN')
                        }
                    })
                else:
                    return Response({
                        'success': False,
                        'message': 'PAN extraction and match API call failed'
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
             
            except Exception as dms_error:
                logger.error(f"DMS download failed, falling back to local storage: {str(dms_error)}")
                use_dms = False
        
        if not use_dms or not selfie_content:

            # Get the latest selfie photo from local storage
            selfie_photo = SessionPhoto.objects.filter(
                session=session,
                photo_type=PhotoType.SELFIE
            ).order_by('-created_at').first()
            
            if not selfie_photo:
                # Try LIVE_CAPTURE as fallback
                selfie_photo = SessionPhoto.objects.filter(
                    session=session,
                    photo_type=PhotoType.LIVE_CAPTURE
                ).order_by('-created_at').first()
            
            if not selfie_photo:
                return Response({
                    'success': False,
                    'message': 'No selfie photo found for this session. Please capture a selfie first.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            selfie_file_path = selfie_photo.file_path
        
        if not use_dms or not pan_content:
            # Get the PAN card photo - check both PANCARD and IDVerification
            pan_photo = SessionPhoto.objects.filter(
                session=session,
                photo_type=PhotoType.PANCARD,
                file_path__contains="pancard_bankusercap"
            ).order_by('-created_at').first()
            
            if not pan_photo:
                # Try to get from IDVerification as fallback
                id_verification = IDVerification.objects.filter(
                    session=session,
                    id_type='PAN'
                ).first()
                
                if id_verification and id_verification.document_image_path:
                    pan_file_path = id_verification.document_image_path
                else:
                    return Response({
                        'success': False,
                        'message': 'No PAN card photo found for this session. Please upload PAN card first.'
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                pan_file_path = pan_photo.file_path
        
            # Call the external PAN extraction and match API
            try:
                from .pan_extraction_match_service import get_pan_extraction_match_service
                pan_service = get_pan_extraction_match_service()
                
                # Use DMS content or file paths
                if use_dms and selfie_content and pan_content:
                    # Pass base64 encoded content to service
                    import base64
                    selfie_base64 = base64.b64encode(selfie_content).decode('utf-8')
                    pan_base64 = base64.b64encode(pan_content).decode('utf-8')
                    result = pan_service.extract_and_match_base64(
                        pan_base64=pan_base64,
                        selfie_base64=selfie_base64
                    )
                else:
                    selfie_path = selfie_file_path if selfie_file_path else (selfie_photo.file_path if selfie_photo else None)
                    if not selfie_path:
                        return Response({
                            'success': False,
                            'message': 'No selfie photo path available'
                        }, status=status.HTTP_400_BAD_REQUEST)
                    result = pan_service.extract_and_match(
                        pan_file_path=pan_file_path,
                        selfie_file_path=selfie_path
                    )
                
                if result:
                    # Extract relevant data from the response
                    pan_data = result.get('pan_data', {})
                    match_percentage = result.get('match_percentage', 0)
                    
                    # Determine if matched based on threshold
                    threshold = settings.VIDEOKYC_SETTINGS.get('FACE_MATCH_THRESHOLD', 0.6)
                    face_matched = match_percentage >= (threshold * 100)  # Convert threshold to percentage
                    
                    # Update session with face match result
                    session.face_matched = face_matched
                    session.face_match_score = match_percentage / 100.0  # Convert to 0-1 scale
                    
                    session.current_step = "MOVEMENT"

                    session.save()

                    channel_layer = get_channel_layer()
                    
                    async_to_sync(channel_layer.group_send)(
                        f"kyc_{session.id}",
                        {
                            "type": "SESSION_STEP_UPDATED",
                            "current_step": "MOVEMENT",
                            "session": {
                                "FACE": True,
                                "current_step": "MOVEMENT"
                            }
                        }
                    )        
                    
                    # Log the audit
                    log_audit(
                        request=request,
                        action='PAN_EXTRACT_AND_MATCH',
                        user=request.user,
                        session=session,
                        metadata={
                            'pan_number': pan_data.get('PAN_NUMBER'),
                            'name': pan_data.get('NAME'),
                            'match_percentage': match_percentage,
                            'face_matched': face_matched
                        }
                    )
                    
                    # Create action log for PAN face match
                    try:
                        SessionActionLog.objects.create(
                            session=session,
                            action='PAN_FACE_MATCHED',
                            description=f'PAN face match result: {"Matched" if face_matched else "Not matched"} - Score: {match_percentage:.2f}%',
                            metadata={
                                'pan_number': pan_data.get('PAN_NUMBER'),
                                'name': pan_data.get('NAME'),
                                'match_percentage': match_percentage,
                                'face_matched': face_matched
                            }
                        )
                    except Exception as log_e:
                        logger.error(f"Failed to create action log: {str(log_e)}")
                    
                    return Response({
                        'success': True,
                        'face_matched': face_matched,
                        'match_percentage': match_percentage,
                        'pan_data': {
                            'pan_number': pan_data.get('PAN_NUMBER'),
                            'name': pan_data.get('NAME'),
                            'fathers_name': pan_data.get('FATHERS_NAME'),
                            'dob': pan_data.get('DOB'),
                            'first_name': pan_data.get('FIRST_NAME'),
                            'middle_name': pan_data.get('MIDDLE_NAME'),
                            'last_name': pan_data.get('LAST_NAME'),
                            'birth_year': pan_data.get('BIRTH_YEAR'),
                            'birth_month': pan_data.get('BIRTH_MONTH'),
                            'birth_day': pan_data.get('BIRTH_DAY'),
                            'type_of_pan': pan_data.get('TYPE_OF_PAN')
                        }
                    })
                else:
                    return Response({
                        'success': False,
                        'message': 'PAN extraction and match API call failed'
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
            except Exception as e:
                logger.error(f"PAN extract and match error: {str(e)}")
                return Response({
                    'success': False,
                    'message': f'Error during PAN extraction and match: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

