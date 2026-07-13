"""
User Serializers for VideoKYC
"""
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import UserRole

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT token serializer with additional user info"""
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Add custom claims
        token['email'] = user.email
        token['role'] = user.role
        token['full_name'] = user.full_name
        token['is_verified'] = user.is_verified
        
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user info to response
        data['user'] = {
            'id': str(self.user.id),
            'email': self.user.email,
            'full_name': self.user.full_name,
            'role': self.user.role,
            'is_verified': self.user.is_verified,
            'is_kyc_complete': self.user.is_kyc_complete,
        }
        
        # Reset failed login attempts on successful login
        self.user.reset_failed_login()
        
        return data


class UserSerializer(serializers.ModelSerializer):
    """User serializer for general use"""
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'phone', 'first_name', 'last_name', 'full_name',
            'date_of_birth', 'role', 'employee_id', 'branch_code', 'department',
            'pan_number', 'aadhaar_last_four', 'address', 'city', 'state', 'pincode',
            'application_id', 'imported_from_crm', 'dms_selfie_id', 'dms_pan_id', 'dms_recording_id',
            'is_active', 'is_verified', 'is_kyc_complete', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_verified', 'is_kyc_complete', 'dms_selfie_id', 'dms_pan_id', 'dms_recording_id']


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'email', 'password', 'password_confirm', 'phone',
            'first_name', 'last_name', 'date_of_birth', 'role'
        ]

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class BankOfficerCreateSerializer(serializers.ModelSerializer):
    """Serializer for bank officer registration"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    
    class Meta:
        model = User
        fields = [
            'email', 'password', 'phone', 'first_name', 'last_name',
            'employee_id', 'branch_code', 'department', 'role'
        ]

    def validate_role(self, value):
        if value not in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR]:
            raise serializers.ValidationError('Invalid role for bank officer')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class CustomerDetailSerializer(serializers.ModelSerializer):
    """Detailed customer serializer for KYC"""
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'phone', 'first_name', 'last_name', 'full_name',
            'date_of_birth', 'pan_number', 'aadhaar_last_four',
            'address', 'city', 'state', 'pincode',
            'is_verified', 'is_kyc_complete', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'is_verified', 'is_kyc_complete']


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change"""
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'Passwords do not match'})
        return attrs


class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user serializer for references"""
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'role', 'phone']

