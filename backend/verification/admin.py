"""
Verification Admin for VideoKYC
"""
from django.contrib import admin
from .models import PhraseVerification, MovementLog, IDVerification, SessionPhoto


@admin.register(PhraseVerification)
class PhraseVerificationAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'phrase', 'is_verified', 'match_score', 'created_at']
    list_filter = ['is_verified', 'created_at']
    search_fields = ['session__id', 'phrase']
    readonly_fields = ['id', 'created_at', 'generated_at']


@admin.register(MovementLog)
class MovementLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'movement_type', 'detected', 'confidence_score', 'created_at']
    list_filter = ['movement_type', 'detected', 'created_at']
    search_fields = ['session__id']
    readonly_fields = ['id', 'created_at', 'instruction_given_at']


@admin.register(IDVerification)
class IDVerificationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'session', 'id_type', 'extracted_id_number', 
        'is_verified', 'face_matched', 'created_at'
    ]
    list_filter = ['id_type', 'is_verified', 'face_matched', 'created_at']
    search_fields = ['session__id', 'extracted_id_number', 'extracted_name']
    readonly_fields = ['id', 'created_at', 'updated_at', 'document_image_hash']


@admin.register(SessionPhoto)
class SessionPhotoAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'session', 'customer', 'photo_type', 'unique_id', 
        'file_size', 'is_encrypted', 'created_at'
    ]
    list_filter = ['photo_type', 'is_encrypted', 'is_archived', 'created_at']
    search_fields = ['session__id', 'customer__email', 'unique_id']
    readonly_fields = ['id', 'unique_id', 'created_at', 'updated_at']

