"""
Movement and ID Verification Views for VideoKYC
"""
import hashlib
import os
import logging
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings

from .models import MovementLog, IDVerification, SessionPhoto, PhotoType
from .serializers import (
    MovementLogSerializer, MovementVerifySerializer,
    IDVerificationSerializer, IDUploadSerializer, FaceMatchSerializer,
    VerificationSummarySerializer
)
from .ocr_service import extract_id_info
from .face_match_service import compare_faces
from .dms_service import get_dms_service
from sessions.models import Session, SessionStatus, SessionOTP, SessionActionLog
from users.permissions import CanConductKYC, IsOwnerOrBankUser
from audit.utils import log_audit
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger('videokyc')


def get_client_ip(request):
    """Get client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


class MovementVerifyView(views.APIView):
    """Verify movement detection result"""
    permission_classes = [AllowAny]

    def post(self, request):
        # Handle authentication for public vs authenticated users
        user = request.user
        access_token = request.headers.get('X-Session-Token') or request.data.get('access_token')
        
        if not user.is_authenticated and not access_token:
            return Response({
                'success': False,
                'message': 'Authentication or access token required'
            }, status=status.HTTP_401_UNAUTHORIZED)
            
        session_from_token = None
        if not user.is_authenticated:
            session_from_token = SessionOTP.verify_access_token(access_token)
            if not session_from_token:
                return Response({
                    'success': False,
                    'message': 'Invalid or expired access token'
                }, status=status.HTTP_401_UNAUTHORIZED)

        serializer = MovementVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Get the movement log
        movement_log = get_object_or_404(
            MovementLog.objects.select_related('session__customer', 'session__bank_officer'),
            id=serializer.validated_data['movement_id']
        )
        
        # Security check: ensure movement belongs to the session from token
        if session_from_token and movement_log.session_id != session_from_token.id:
            return Response({
                'success': False,
                'message': 'Movement does not belong to this session'
            }, status=status.HTTP_403_FORBIDDEN)

        # Update movement log
        movement_log.detected = serializer.validated_data['detected']
        movement_log.confidence_score = serializer.validated_data['confidence_score']
        movement_log.detected_at = timezone.now()
        movement_log.landmarks_data = serializer.validated_data.get('landmarks_data', {})
        movement_log.frame_reference = serializer.validated_data.get('frame_reference', '')
        movement_log.save()

        # Check if all required movements are completed
        # Use session_id with .hex to ensure UUID format matches database storage
        session = movement_log.session
        completed_movements = MovementLog.objects.filter(
            session_id=session.pk.hex,
            detected=True
        ).count()
        
        # Require at least 3 successful movements
        if completed_movements >= 3:
            session.movement_verified = True
            session.current_step = "PHRASE"
            session.save()

        channel_layer = get_channel_layer()
                
        async_to_sync(channel_layer.group_send)(
            f"kyc_{session.id}",
            {
                "type": "SESSION_STEP_UPDATED",
                "current_step": "PHRASE",
                "session": {
                    "MOVEMENT": True,
                    "current_step": "PHRASE"
                }
            }
        )  
        
        log_audit(
            request=request,
            action='MOVEMENT_VERIFIED' if movement_log.detected else 'MOVEMENT_FAILED',
            user=user if user.is_authenticated else session.customer,
            session=session,
            metadata={
                'movement_id': str(movement_log.id),
                'movement_type': movement_log.movement_type,
                'confidence_score': movement_log.confidence_score,
                'total_completed': completed_movements
            }
        )
        
        return Response({
            'success': True,
            'movement': MovementLogSerializer(movement_log).data,
            'movements_completed': completed_movements,
            'movement_verified': session.movement_verified
        })


class IDUploadView(views.APIView):
    """Upload ID document for verification"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = IDUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session_id = serializer.validated_data['session_id']

        # Get session
        session = get_object_or_404(
            Session.objects.select_related('customer', 'bank_officer'),
            id=session_id
        )

        document_image = serializer.validated_data['document_image']
        id_type = serializer.validated_data['id_type']

        # Save document image
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'id_documents', str(session.id))
        os.makedirs(upload_dir, exist_ok=True)

        file_ext = os.path.splitext(document_image.name)[1]
        file_name = f"{id_type}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
        file_path = os.path.join(upload_dir, file_name)

        # Save file
        with open(file_path, 'wb+') as destination:
            for chunk in document_image.chunks():
                destination.write(chunk)

        # Calculate hash
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()

        # Create ID verification record using session_id to bypass model type checking
        # This is necessary because Django's app registry has conflicts between
        # our 'sessions' app and 'django.contrib.sessions'
        # Use .hex to get the UUID without hyphens (matches database storage format)
        id_verification = IDVerification(
            id_type=id_type,
            document_image_path=file_path,
            document_image_hash=file_hash
        )
        id_verification.session_id = session.pk.hex
        id_verification.save()
        
        # Create SessionPhoto entry for the ID document
        session_photo = None
        try:
            # Map IDType to PhotoType
            if id_type == 'PAN':
                photo_type = PhotoType.PANCARD
            elif id_type == 'AADHAAR':
                photo_type = PhotoType.ADHAARCARD
            else:
                photo_type = PhotoType.SELFIE
            
            # Get file size
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            
            session_photo = SessionPhoto.objects.create(
                session=session,
                customer=session.customer,
                photo_type=photo_type,
                file_path=file_path,
                file_size=file_size,
                file_format=file_ext.lstrip('.')
            )
            logger.info(f"ID document photo saved to SessionPhoto: {session_photo.id} for session {session.id}, type: {photo_type}")
        except Exception as photo_error:
            logger.error(f"Error creating SessionPhoto record for ID document: {str(photo_error)}")
        
        # Trigger OCR processing asynchronously (with fallback for development)
        try:
            from .tasks import process_id_ocr
            process_id_ocr.delay(str(id_verification.id))
        except Exception as e:
            # If Celery/Redis is unavailable, process synchronously in development
            logger.warning(f"Celery unavailable, processing OCR synchronously: {str(e)}")
            try:
                from .ocr_service import extract_id_info
                ocr_result = extract_id_info(file_path, id_type)
                id_verification.extracted_name = ocr_result.get('name', '')
                id_verification.extracted_id_number = ocr_result.get('id_number', '')
                id_verification.extracted_dob = ocr_result.get('dob')
                id_verification.ocr_raw_response = ocr_result
                id_verification.ocr_processed = True
                id_verification.save()
            except Exception as ocr_error:
                logger.error(f"OCR processing failed: {str(ocr_error)}")
        
        # Upload to DMS (Document Management System)
        dms_upload_result = None
        dms_item_id = None
        try:
            dms_service = get_dms_service()
            # Get customer ID if available
            customer_id = None
            if session.customer:
                customer_id = str(session.customer.id)
            
            dms_result = dms_service.upload_id_document(
                file_path=file_path,
                id_type=id_type,
                customer_id=customer_id,
                session_id=str(session.id)
            )
            
            if dms_result:
                dms_upload_result = dms_result
                # Try to extract ItemID from response
                try:
                    if isinstance(dms_result, list) and len(dms_result) > 0:
                        dms_item_id = dms_result[0].get('ItemID')
                except Exception:
                    pass
                logger.info(f"Document uploaded to DMS successfully: {dms_item_id}")
            else:
                logger.warning(f"DMS upload returned no result for session {session.id}")
        except Exception as dms_error:
            # Log but don't fail the upload if DMS fails
            logger.error(f"DMS upload failed: {str(dms_error)}")
        
        log_audit(
            request=request,
            action='ID_DOCUMENT_UPLOADED',
            user=request.user,
            session=session,
            metadata={
                'verification_id': str(id_verification.id),
                'id_type': id_type,
                'file_hash': file_hash,
                'dms_item_id': dms_item_id,
                'dms_upload_success': dms_item_id is not None
            }
        )
        
        # Create action log for ID document upload
        try:
            SessionActionLog.objects.create(
                session=session,
                action='ID_DOCUMENT_UPLOADED',
                description=f'ID document uploaded: {id_type}',
                metadata={
                    'verification_id': str(id_verification.id),
                    'id_type': id_type,
                    'file_hash': file_hash
                }
            )
        except Exception as e:
            logger.error(f"Failed to create action log: {str(e)}")
        
        return Response({
            'success': True,
            'message': 'Document uploaded successfully. Processing OCR.',
            'verification': IDVerificationSerializer(id_verification).data,
            'dms_uploaded': dms_item_id is not None,
            'dms_item_id': dms_item_id
        }, status=status.HTTP_201_CREATED)


class IDVerifyView(views.APIView):
    """Get ID verification status and manually verify"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def get(self, request, verification_id):
        id_verification = get_object_or_404(IDVerification, id=verification_id)
        return Response({
            'success': True,
            'verification': IDVerificationSerializer(id_verification).data
        })

    def post(self, request, verification_id):
        """Manual verification by bank officer"""
        id_verification = get_object_or_404(IDVerification, id=verification_id)
        
        id_verification.is_verified = True
        id_verification.verified_at = timezone.now()
        id_verification.verified_by = request.user
        id_verification.save()
        
        # Update session
        session = id_verification.session
        session.id_verified = True
        session.save()
        
        log_audit(
            request=request,
            action='ID_MANUALLY_VERIFIED',
            user=request.user,
            session=session,
            metadata={
                'verification_id': str(id_verification.id),
                'id_type': id_verification.id_type
            }
        )
        
        return Response({
            'success': True,
            'message': 'ID verified successfully',
            'verification': IDVerificationSerializer(id_verification).data
        })


class PublicIDUploadView(views.APIView):
    """Upload ID document using access token (Public - no auth required)"""
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        # Get access token from header or data
        access_token = request.headers.get('X-Session-Token') or request.data.get('access_token')

        if not access_token:
            return Response({
                'success': False,
                'message': 'Access token required'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # Verify token
        session = SessionOTP.verify_access_token(access_token)

        if not session:
            return Response({
                'success': False,
                'message': 'Invalid or expired access token'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # For public upload, we don't require session_id in form data since it's derived from token
        # But we need to validate id_type and document_image
        id_type = request.data.get('id_type')
        document_image = request.FILES.get('document_image')
        
        if not id_type:
            return Response({
                'success': False,
                'message': 'id_type is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not document_image:
            return Response({
                'success': False,
                'message': 'document_image is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate id_type against IDType choices
        from .models import IDType
        if id_type not in IDType.values:
            return Response({
                'success': False,
                'message': f'Invalid id_type. Must be one of: {list(IDType.values)}'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Save document image
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'id_documents', str(session.id))
        os.makedirs(upload_dir, exist_ok=True)

        file_ext = os.path.splitext(document_image.name)[1]
        file_name = f"{id_type}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
        file_path = os.path.join(upload_dir, file_name)

        # Save file
        with open(file_path, 'wb+') as destination:
            for chunk in document_image.chunks():
                destination.write(chunk)

        # Calculate hash
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()

        # Create ID verification record
        id_verification = IDVerification(
            id_type=id_type,
            document_image_path=file_path,
            document_image_hash=file_hash
        )
        id_verification.session_id = session.pk.hex
        id_verification.save()
        
        # Create SessionPhoto entry for the ID document (Public ID Upload)
        session_photo = None
        try:
            # Map IDType to PhotoType
            if id_type == 'PAN':
                photo_type = PhotoType.PANCARD
            elif id_type == 'AADHAAR':
                photo_type = PhotoType.ADHAARCARD
            else:
                photo_type = PhotoType.SELFIE
            
            # Get file size
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            
            session_photo = SessionPhoto.objects.create(
                session=session,
                customer=session.customer,
                photo_type=photo_type,
                file_path=file_path,
                file_size=file_size,
                file_format=file_ext.lstrip('.')
            )
            logger.info(f"ID document photo saved to SessionPhoto (public upload): {session_photo.id} for session {session.id}, type: {photo_type}")
        except Exception as photo_error:
            logger.error(f"Error creating SessionPhoto record for ID document (public upload): {str(photo_error)}")
        
        # Trigger OCR processing asynchronously (with fallback for development)
        try:
            from .tasks import process_id_ocr
            process_id_ocr.delay(str(id_verification.id))
        except Exception as e:
            logger.warning(f"Celery unavailable, processing OCR synchronously: {str(e)}")
            try:
                from .ocr_service import extract_id_info
                ocr_result = extract_id_info(file_path, id_type)
                id_verification.extracted_name = ocr_result.get('name', '')
                id_verification.extracted_id_number = ocr_result.get('id_number', '')
                id_verification.extracted_dob = ocr_result.get('dob')
                id_verification.ocr_raw_response = ocr_result
                id_verification.ocr_processed = True
                id_verification.save()
            except Exception as ocr_error:
                logger.error(f"OCR processing failed: {str(ocr_error)}")
        
        # Upload to DMS (Document Management System)
        dms_upload_result = None
        dms_item_id = None
        try:
            dms_service = get_dms_service()
            # Get customer ID if available
            customer_id = None
            if session.customer:
                customer_id = str(session.customer.id)
            
            dms_result = dms_service.upload_id_document(
                file_path=file_path,
                id_type=id_type,
                customer_id=customer_id,
                session_id=str(session.id)
            )
            
            if dms_result:
                dms_upload_result = dms_result
                # Try to extract ItemID from response
                try:
                    if isinstance(dms_result, list) and len(dms_result) > 0:
                        dms_item_id = dms_result[0].get('ItemID')
                except Exception:
                    pass
                logger.info(f"Document uploaded to DMS successfully: {dms_item_id}")
            else:
                logger.warning(f"DMS upload returned no result for session {session.id}")
        except Exception as dms_error:
            # Log but don't fail the upload if DMS fails
            logger.error(f"DMS upload failed: {str(dms_error)}")
        
        log_audit(
            request=request,
            action='ID_DOCUMENT_UPLOADED_VIA_OTP',
            user=session.customer,
            session=session,
            metadata={
                'verification_id': str(id_verification.id),
                'id_type': id_type,
                'file_hash': file_hash,
                'ip_address': get_client_ip(request),
                'dms_item_id': dms_item_id,
                'dms_upload_success': dms_item_id is not None
            }
        )
        
        return Response({
            'success': True,
            'message': 'Document uploaded successfully. Processing OCR.',
            'verification': IDVerificationSerializer(id_verification).data,
            'dms_uploaded': dms_item_id is not None,
            'dms_item_id': dms_item_id
        }, status=status.HTTP_201_CREATED)


class SessionIDDocumentsView(views.APIView):
    """Get all ID documents for a session (for bank users to preview)"""
    permission_classes = [IsAuthenticated, CanConductKYC]
    
    def get(self, request, session_id):
        # Get session

        session = get_object_or_404(Session.objects.select_related('customer'), id=session_id)
        customer = session.customer
        
        # Build response with document URLs
        documents = []
        
        # Check if customer has DMS PAN document (dms_pan_id from User model)
        if customer.dms_pan_id:
            try:
                from utils.dms_service import DMSService
                dms_content, content_type = DMSService.download_document(customer.dms_pan_id)
                
                # Convert to base64 for display
                import base64
                base64_content = base64.b64encode(dms_content).decode('utf-8')
                data_url = f"data:{content_type};base64,{base64_content}"
                
                documents.append({
                    'id': str(customer.dms_pan_id),
                    'id_type': 'PAN',
                    'id_type_display': 'PAN Card',
                    'extracted_name': None,
                    'extracted_id_number': None,
                    'is_verified': False,
                    'document_url': data_url,
                    'dms_id': customer.dms_pan_id,
                    'dms_source': True,
                    'created_at': None
                })
            except Exception as e:
                logger.error(f"Failed to download DMS PAN: {str(e)}")
        
        # Check if customer has DMS selfie document
        if customer.dms_selfie_id:
            try:
                from utils.dms_service import DMSService
                dms_content, content_type = DMSService.download_document(customer.dms_selfie_id)

                import base64
                base64_content = base64.b64encode(dms_content).decode('utf-8')
                data_url = f"data:{content_type};base64,{base64_content}"

                documents.append({
                    'id': str(customer.dms_selfie_id),
                    'id_type': 'SELFIE',
                    'id_type_display': 'Selfie Photo',
                    'extracted_name': None,
                    'extracted_id_number': None,
                    'is_verified': False,
                    'document_url': data_url,
                    'dms_id': customer.dms_selfie_id,
                    'dms_source': True,
                    'created_at': None
                })
            except Exception as e:
                logger.error(f"Failed to download DMS Selfie: {str(e)}")

        # Check if customer has DMS recording document
        if customer.dms_recording_id:
            try:
                from utils.dms_service import DMSService
                dms_content, content_type = DMSService.download_document(customer.dms_recording_id)

                import base64
                base64_content = base64.b64encode(dms_content).decode('utf-8')
                data_url = f"data:{content_type};base64,{base64_content}"

                documents.append({
                    'id': str(customer.dms_recording_id),
                    'id_type': 'RECORDING',
                    'id_type_display': 'Video Recording',
                    'extracted_name': None,
                    'extracted_id_number': None,
                    'is_verified': False,
                    'document_url': data_url,
                    'dms_id': customer.dms_recording_id,
                    'dms_source': True,
                    'created_at': None
                })
            except Exception as e:
                logger.error(f"Failed to download DMS recording: {str(e)}")

        # Get all ID verifications for this session
        # id_verifications = IDVerification.objects.filter(session=session).order_by('-created_at')

        # for verification in id_verifications:
        #     doc_path = str(verification.document_image_path) if verification.document_image_path else None
        #     if doc_path and os.path.exists(doc_path):
        #         # Convert absolute path to URL path
        #         media_root = str(settings.MEDIA_ROOT)
        #         if doc_path.startswith(media_root):
        #             doc_url = '/media/' + doc_path[len(media_root):].replace('\\', '/').lstrip('/')
        #         else:
        #             doc_url = '/media/id_documents/' + str(session.id) + '/' + os.path.basename(doc_path)
                
        #         documents.append({
        #             'id': str(verification.id),
        #             'id_type': verification.id_type,
        #             'id_type_display': verification.get_id_type_display(),
        #             'extracted_name': verification.extracted_name,
        #             'extracted_id_number': verification.extracted_id_number,
        #             'is_verified': verification.is_verified,
        #             'document_url': doc_url,
        #             'dms_source': False,
        #             'created_at': verification.created_at.isoformat()
        #         })
        
        # # Also get PAN card photos from SessionPhoto (captured by bank officer)
        # from verification.models import SessionPhoto, PhotoType
        # session_photos = SessionPhoto.objects.filter(
        #     session=session,
        #     photo_type__in=[PhotoType.PANCARD, PhotoType.ADHAARCARD]
        # ).order_by('-created_at')[:1]
        
        # for photo in session_photos:
        #     doc_path = str(photo.file_path) if photo.file_path else None
            
        #     # Check if it's a DMS path
        #     if doc_path and doc_path.startswith('dms://'):
        #         dms_id = doc_path.replace('dms://', '')
        #         try:
        #             from utils.dms_service import DMSService
        #             dms_content, content_type = DMSService.download_document(dms_id)
                    
        #             import base64
        #             base64_content = base64.b64encode(dms_content).decode('utf-8')
        #             data_url = f"data:{content_type};base64,{base64_content}"
                    
        #             id_type = 'PAN' if photo.photo_type == PhotoType.PANCARD else 'AADHAAR'
                    
        #             documents.append({
        #                 'id': str(photo.id),
        #                 'id_type': id_type,
        #                 'id_type_display': photo.get_photo_type_display(),
        #                 'extracted_name': None,
        #                 'extracted_id_number': None,
        #                 'is_verified': False,
        #                 'document_url': data_url,
        #                 'dms_id': dms_id,
        #                 'dms_source': True,
        #                 'created_at': photo.created_at.isoformat()
        #             })
        #             continue
        #         except Exception as e:
        #             logger.error(f"Failed to download DMS photo: {str(e)}")
            
        #     if doc_path and os.path.exists(doc_path):
        #         # Convert absolute path to URL path
        #         media_root = str(settings.MEDIA_ROOT)
        #         if doc_path.startswith(media_root):
        #             doc_url = '/media/' + doc_path[len(media_root):].replace('\\', '/').lstrip('/')
        #         else:
        #             doc_url = '/media/' + os.path.basename(doc_path)
                
        #         # Determine ID type from photo type
        #         id_type = 'PAN' if photo.photo_type == PhotoType.PANCARD else 'AADHAAR'
                
        #         documents.append({
        #             'id': str(photo.id),
        #             'id_type': id_type,
        #             'id_type_display': photo.get_photo_type_display(),
        #             'extracted_name': None,
        #             'extracted_id_number': None,
        #             'is_verified': False,
        #             'document_url': doc_url,
        #             'dms_source': False,
        #             'created_at': photo.created_at.isoformat()
        #         })
        
        return Response({
            'success': True,
            'session_id': str(session_id),
            'documents': documents
        })


class PANCaptureView(views.APIView):
    """Capture photo of customer displaying their ID (for bank officer to take)"""
    permission_classes = [IsAuthenticated, CanConductKYC]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        session_id = request.data.get('session_id')
        photo = request.FILES.get('photo')
        
        if not session_id:
            return Response({
                'success': False,
                'message': 'session_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not photo:
            return Response({
                'success': False,
                'message': 'photo is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get session
        session = get_object_or_404(
            Session.objects.select_related('customer', 'bank_officer'),
            id=session_id
        )
        
        customer = session.customer
        use_dms = customer.imported_from_crm and customer.application_id
        dms_id = None
        file_hash = None
        
        if use_dms:
            # Upload to DMS instead of local storage
            try:
                from utils.dms_service import DMSService
                
                # Read photo content
                photo_content = photo.read()
                
                # Generate file name
                file_ext = os.path.splitext(photo.name)[1] or '.jpg'
                file_name = f"pancard_{customer.application_id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
                
                # Upload to DMS
                dms_result = DMSService.upload_pan_card(photo_content, file_name, customer.application_id)
                dms_id = dms_result.get('dms_id')
                
                # Save DMS ID to customer
                customer.dms_pan_id = dms_id
                customer.save(update_fields=['dms_pan_id'])
                
                # Calculate hash for audit
                file_hash = hashlib.sha256(photo_content).hexdigest()
                file_size = len(photo_content)
                file_path = f"dms://{dms_id}"
                
                logger.info(f"PAN card uploaded to DMS: DMS ID: {dms_id} for customer {customer.email}")
                
            except Exception as dms_error:
                logger.error(f"DMS PAN upload failed, falling back to local storage: {str(dms_error)}")
                use_dms = False
                dms_id = None
        
        if not use_dms:
            # Local storage fallback
            # Save photo to id_documents folder with bankusercap naming
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'id_documents', str(session.id))
            os.makedirs(upload_dir, exist_ok=True)
            
            file_ext = os.path.splitext(photo.name)[1] or '.jpg'
            file_name = f"pancard_bankusercap_{timezone.now().strftime('%Y%m%d_%H%M%S')}{file_ext}"
            file_path = os.path.join(upload_dir, file_name)
            
            # Save file
            with open(file_path, 'wb+') as destination:
                for chunk in photo.chunks():
                    destination.write(chunk)
            
            # Calculate hash
            with open(file_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
            
            # Get file size
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        
        # Create SessionPhoto entry for PAN capture
        session_photo = SessionPhoto.objects.create(
            session=session,
            customer=customer,
            photo_type=PhotoType.PANCARD,
            file_path=file_path,
            file_size=file_size,
            file_hash_sha256=file_hash,
            file_format=file_ext.lstrip('.') if 'file_ext' in dir() else 'jpg'
        )
        
        log_audit(
            request=request,
            action='PAN_CAPTURED',
            user=request.user,
            session=session,
            metadata={
                'photo_id': str(session_photo.id),
                'file_hash': file_hash,
                'dms_id': dms_id,
                'dms_source': use_dms
            }
        )
        
        # Create action log for PAN capture
        try:
            SessionActionLog.objects.create(
                session=session,
                action='PAN_CAPTURED',
                description=f'PAN card captured by bank officer - {file_size} bytes' + (' (DMS)' if use_dms else ''),
                metadata={
                    'photo_id': str(session_photo.id),
                    'file_hash': file_hash,
                    'file_size': file_size,
                    'dms_id': dms_id,
                    'dms_source': use_dms
                }
            )
        except Exception as e:
            logger.error(f"Failed to create action log: {str(e)}")
        
        # Get URL for the photo
        if use_dms and dms_id:
            photo_url = f"dms://{dms_id}"
        else:
            media_root = settings.MEDIA_ROOT
            photo_url = '/media/id_documents/' + str(session.id) + '/' + file_name
        
        session.pan_captured = True

        session.current_step = "FACE"

        session.save(update_fields=['pan_captured', 'current_step'])

        channel_layer = get_channel_layer()
        
        async_to_sync(channel_layer.group_send)(
            f"kyc_{session.id}",
            {
                "type": "SESSION_STEP_UPDATED",
                "current_step": "FACE",
                "session": {
                    "pan_captured": True,
                    "current_step": "FACE"
                }
            }
        )

        return Response({
            'success': True,
            'message': 'PAN capture photo saved successfully',
            'photo': {
                'id': str(session_photo.id),
                'photo_url': photo_url,
                'created_at': session_photo.created_at.isoformat(),
                'dms_id': dms_id,
                'dms_source': use_dms
            }
        }, status=status.HTTP_201_CREATED)


class DMSDownloadView(views.APIView):
    """Download document from DMS by ID"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, dms_id):
        """Download a document from DMS"""
        if not dms_id:
            return Response(
                {'error': 'DMS ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from utils.dms_service import DMSService
            content, content_type = DMSService.download_document(dms_id)
            
            # Return the raw binary with appropriate headers
            from django.http import HttpResponse
            response = HttpResponse(content, content_type=content_type)
            response['Content-Disposition'] = f'inline; filename="document_{dms_id}"'
            response['Cache-Control'] = 'no-store, no-cache'
            return response
            
        except Exception as e:
            logger.error(f"DMS download failed for {dms_id}: {str(e)}")
            return Response(
                {'error': f'Failed to download document: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

