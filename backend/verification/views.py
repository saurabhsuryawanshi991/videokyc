"""
Verification Views for VideoKYC
"""
import random
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

from .models import PhraseVerification, MovementLog, IDVerification, MovementType
from .serializers import (
    PhraseVerificationSerializer, PhraseGenerateSerializer, PhraseVerifySerializer,
    MovementLogSerializer, MovementTriggerSerializer, MovementVerifySerializer,
    IDVerificationSerializer, IDUploadSerializer, FaceMatchSerializer,
    VerificationSummarySerializer
)
from .phrase_generator import generate_random_phrase, calculate_phrase_match_score
from sessions.models import Session, SessionStatus, SessionActionLog
from users.permissions import CanConductKYC, IsOwnerOrBankUser
from audit.utils import log_audit


class PhraseGenerateView(views.APIView):
    """Generate random phrase for verification"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def post(self, request):
        serializer = PhraseGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(
            Session, 
            id=serializer.validated_data['session_id'],
            status=SessionStatus.IN_PROGRESS
        )
        
        # Generate phrase
        word_count = serializer.validated_data.get('word_count', 4)
        phrase, words = generate_random_phrase(word_count)
        
        # Set expiry (60 seconds as per RBI)
        expiry_seconds = settings.VIDEOKYC_SETTINGS.get('PHRASE_EXPIRY_SECONDS', 60)
        expires_at = timezone.now() + timedelta(seconds=expiry_seconds)
        
        # Get attempt number - use session_id with .hex for UUID format compatibility
        previous_attempts = PhraseVerification.objects.filter(session_id=session.pk.hex).count()

        # Create phrase verification using session_id with .hex to bypass model type checking
        phrase_verification = PhraseVerification(
            phrase=phrase,
            phrase_words=words,
            expires_at=expires_at,
            attempt_number=previous_attempts + 1
        )
        phrase_verification.session_id = session.pk.hex
        phrase_verification.save()
        
        log_audit(
            request=request,
            action='PHRASE_GENERATED',
            user=request.user,
            session=session,
            metadata={
                'phrase_id': str(phrase_verification.id),
                'word_count': word_count,
                'expires_at': str(expires_at)
            }
        )
        
        # Create action log for phrase generation
        SessionActionLog.objects.create(
            session=session,
            action='PHRASE_GENERATED',
            description=f'Phrase generated for verification - {word_count} words',
            metadata={
                'phrase_id': str(phrase_verification.id),
                'word_count': word_count
            }
        )
        
        return Response({
            'success': True,
            'phrase': PhraseVerificationSerializer(phrase_verification).data
        })


class PhraseVerifyView(views.APIView):
    """Verify spoken phrase against generated phrase"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PhraseVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        phrase_verification = get_object_or_404(
            PhraseVerification,
            id=serializer.validated_data['phrase_id']
        )
        
        # Check if expired
        if phrase_verification.is_expired:
            return Response({
                'success': False,
                'message': 'Phrase has expired',
                'is_expired': True
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Calculate match score
        spoken_text = serializer.validated_data['spoken_text']
        spoken_words = serializer.validated_data.get('spoken_words', spoken_text.split())
        
        match_score = calculate_phrase_match_score(
            phrase_verification.phrase_words,
            spoken_words
        )
        
        # Threshold for verification (70%)
        is_verified = match_score >= 0.7
        
        # Update verification
        phrase_verification.spoken_text = spoken_text
        phrase_verification.match_score = match_score
        phrase_verification.is_verified = is_verified
        phrase_verification.verified_at = timezone.now()
        phrase_verification.save()
        
        # Update session if verified
        if is_verified:
            phrase_verification.session.phrase_verified = True
            phrase_verification.session.save()
        
        log_audit(
            request=request,
            action='PHRASE_VERIFIED' if is_verified else 'PHRASE_VERIFICATION_FAILED',
            user=request.user,
            session=phrase_verification.session,
            metadata={
                'phrase_id': str(phrase_verification.id),
                'match_score': match_score,
                'is_verified': is_verified
            }
        )
        
        # Create action log for phrase verification
        SessionActionLog.objects.create(
            session=phrase_verification.session,
            action='PHRASE_VERIFIED',
            description=f'Phrase verification {"successful" if is_verified else "failed"} - Match score: {match_score:.2%}',
            metadata={
                'phrase_id': str(phrase_verification.id),
                'match_score': match_score,
                'is_verified': is_verified
            }
        )
        
        return Response({
            'success': is_verified,
            'message': 'Phrase verified successfully' if is_verified else 'Phrase verification failed',
            'match_score': match_score,
            'is_verified': is_verified,
            'phrase': PhraseVerificationSerializer(phrase_verification).data
        })


class PhraseConfirmView(views.APIView):
    """Manually confirm phrase verification by bank officer"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def post(self, request):
        from .serializers import PhraseConfirmSerializer
        serializer = PhraseConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        phrase_id = serializer.validated_data['phrase_id']
        
        phrase_verification = get_object_or_404(
            PhraseVerification,
            id=phrase_id
        )
        
        # Manually confirm the phrase verification
        phrase_verification.is_verified = True
        phrase_verification.match_score = 1.0
        phrase_verification.verified_at = timezone.now()
        phrase_verification.spoken_text = 'Manually confirmed by bank officer'
        phrase_verification.save()
        
        # Update session phrase_verified status
        session = phrase_verification.session
        session.phrase_verified = True
        session.save()
        
        log_audit(
            request=request,
            action='PHRASE_MANUALLY_CONFIRMED',
            user=request.user,
            session=session,
            metadata={
                'phrase_id': str(phrase_verification.id),
                'method': 'manual_confirmation'
            }
        )
        
        # Create action log
        SessionActionLog.objects.create(
            session=session,
            action='PHRASE_MANUALLY_CONFIRMED',
            description='Phrase verification manually confirmed by bank officer',
            metadata={
                'phrase_id': str(phrase_verification.id)
            }
        )
        
        return Response({
            'success': True,
            'message': 'Phrase verification confirmed manually',
            'phrase': PhraseVerificationSerializer(phrase_verification).data
        })


class MovementTriggerView(views.APIView):
    """Trigger movement detection instruction"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def post(self, request):
        serializer = MovementTriggerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(
            Session,
            id=serializer.validated_data['session_id'],
            status__in=[SessionStatus.WAITING, SessionStatus.IN_PROGRESS, SessionStatus.SCHEDULED]
        )
        
        # Select movement type
        if serializer.validated_data.get('random_movement', True):
            movement_type = random.choice(list(MovementType))
        else:
            movement_type = serializer.validated_data.get('movement_type')
        
        # Create movement log using session_id with .hex to bypass model type checking
        # and ensure UUID format matches database storage (without hyphens)
        movement_log = MovementLog(movement_type=movement_type)
        movement_log.session_id = session.pk.hex
        movement_log.save()
        
        # Send WebSocket message to notify customer about movement instruction
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        
        channel_layer = get_channel_layer()
        if channel_layer:
            room_group_name = f'kyc_{session.id}'
            async_to_sync(channel_layer.group_send)(
                room_group_name,
                {
                    'type': 'movement_instruction',
                    'instruction': movement_type,
                    'movement_id': str(movement_log.id),
                    'sender_id': str(request.user.id),
                    'timestamp': str(timezone.now())
                }
            )
        
        log_audit(
            request=request,
            action='MOVEMENT_TRIGGERED',
            user=request.user,
            session=session,
            metadata={
                'movement_id': str(movement_log.id),
                'movement_type': movement_type
            }
        )
        
        # Create action log for movement trigger
        SessionActionLog.objects.create(
            session=session,
            action='MOVEMENT_TRIGGERED',
            description=f'Movement challenge triggered: {movement_type}',
            metadata={
                'movement_id': str(movement_log.id),
                'movement_type': movement_type
            }
        )
        
        return Response({
            'success': True,
            'movement': MovementLogSerializer(movement_log).data
        })

