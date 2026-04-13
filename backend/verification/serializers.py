"""
Verification Serializers for VideoKYC
"""
from rest_framework import serializers
from .models import PhraseVerification, MovementLog, IDVerification, MovementType, IDType, SessionPhoto, PhotoType


class PhraseVerificationSerializer(serializers.ModelSerializer):
    """Serializer for phrase verification"""
    is_expired = serializers.ReadOnlyField()
    
    class Meta:
        model = PhraseVerification
        fields = [
            'id', 'session', 'phrase', 'phrase_words', 'generated_at', 
            'expires_at', 'is_verified', 'verified_at', 'match_score',
            'attempt_number', 'is_expired'
        ]
        read_only_fields = ['id', 'generated_at', 'phrase', 'phrase_words', 'expires_at']


class PhraseGenerateSerializer(serializers.Serializer):
    """Serializer for generating new phrase"""
    session_id = serializers.UUIDField()
    word_count = serializers.IntegerField(default=4, min_value=3, max_value=6)


class PhraseVerifySerializer(serializers.Serializer):
    """Serializer for verifying spoken phrase"""
    phrase_id = serializers.UUIDField()
    spoken_text = serializers.CharField()
    spoken_words = serializers.ListField(child=serializers.CharField(), required=False)


class PhraseConfirmSerializer(serializers.Serializer):
    """Serializer for manually confirming phrase verification"""
    phrase_id = serializers.UUIDField()


class MovementLogSerializer(serializers.ModelSerializer):
    """Serializer for movement log"""
    movement_type_display = serializers.CharField(source='get_movement_type_display', read_only=True)
    
    class Meta:
        model = MovementLog
        fields = [
            'id', 'session', 'movement_type', 'movement_type_display',
            'instruction_given_at', 'detected', 'detected_at',
            'confidence_score', 'created_at'
        ]
        read_only_fields = ['id', 'instruction_given_at', 'created_at']


class MovementTriggerSerializer(serializers.Serializer):
    """Serializer for triggering movement detection"""
    session_id = serializers.UUIDField()
    movement_type = serializers.ChoiceField(choices=MovementType.choices, required=False)
    random_movement = serializers.BooleanField(default=True)


class MovementVerifySerializer(serializers.Serializer):
    """Serializer for verifying movement detection"""
    movement_id = serializers.UUIDField()
    detected = serializers.BooleanField()
    confidence_score = serializers.FloatField(min_value=0, max_value=1, default=1.0, required=False)
    landmarks_data = serializers.JSONField(required=False)
    frame_reference = serializers.CharField(required=False)


class IDVerificationSerializer(serializers.ModelSerializer):
    """Serializer for ID verification"""
    id_type_display = serializers.CharField(source='get_id_type_display', read_only=True)
    
    class Meta:
        model = IDVerification
        fields = [
            'id', 'session', 'id_type', 'id_type_display',
            'extracted_name', 'extracted_id_number', 'extracted_dob',
            'ocr_confidence', 'id_number_valid', 'id_format_valid',
            'face_match_score', 'face_matched', 'is_verified',
            'verification_errors', 'verified_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class IDUploadSerializer(serializers.Serializer):
    """Serializer for ID document upload"""
    session_id = serializers.UUIDField()
    id_type = serializers.ChoiceField(choices=IDType.choices)
    document_image = serializers.ImageField()


class IDVerifyRequestSerializer(serializers.Serializer):
    """Serializer for ID verification request"""
    verification_id = serializers.UUIDField()
    live_capture = serializers.ImageField(required=False)


class FaceMatchSerializer(serializers.Serializer):
    """Serializer for face match request"""
    session_id = serializers.UUIDField()
    id_verification_id = serializers.UUIDField(required=False)  # Optional now - will be auto-detected
    live_capture = serializers.ImageField()


class VerificationSummarySerializer(serializers.Serializer):
    """Summary of all verifications for a session"""
    session_id = serializers.UUIDField()
    phrase_verified = serializers.BooleanField()
    phrase_attempts = serializers.IntegerField()
    movement_verified = serializers.BooleanField()
    movements_completed = serializers.IntegerField()
    movements_total = serializers.IntegerField()
    id_verified = serializers.BooleanField()
    face_matched = serializers.BooleanField()
    overall_status = serializers.CharField()


class SessionPhotoSerializer(serializers.ModelSerializer):
    """Serializer for session photo"""
    photo_type_display = serializers.CharField(source='get_photo_type_display', read_only=True)
    
    class Meta:
        model = SessionPhoto
        fields = [
            'id', 'session', 'customer', 'photo_type', 'photo_type_display',
            'unique_id', 'file_path', 'file_size', 'file_format',
            'width', 'height', 'is_encrypted', 'access_count',
            'last_accessed_at', 'is_archived', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'unique_id', 'created_at', 'updated_at']


class PhotoCaptureSerializer(serializers.Serializer):
    """Serializer for photo capture request"""
    session_id = serializers.UUIDField()
    photo_type = serializers.ChoiceField(
        choices=PhotoType.choices,
        default=PhotoType.SELFIE
    )


class IDDocumentPhotoSerializer(serializers.Serializer):
    """Serializer for ID document photo upload request"""
    session_id = serializers.UUIDField()
    id_type = serializers.ChoiceField(choices=IDType.choices)
    document_image = serializers.ImageField()

