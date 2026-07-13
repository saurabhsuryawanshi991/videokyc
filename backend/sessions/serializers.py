"""
Session Serializers for VideoKYC
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Session, SessionStatus, SessionActionLog
from users.serializers import UserMinimalSerializer, CustomerDetailSerializer
from users.models import UserRole

User = get_user_model()


class SessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a new KYC session"""

    class Meta:
        model = Session
        fields = [
            'scheduled_at', 'customer_latitude', 'customer_longitude',
            'customer_ip_address', 'customer_user_agent', 'customer_device_info',
            'bank_officer'
        ]

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['customer'] = user
        validated_data['status'] = SessionStatus.SCHEDULED
        # Set bank_officer if user is a bank user
        if hasattr(user, 'role') and user.role in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR, UserRole.ADMIN]:
            validated_data['bank_officer'] = user
        return super().create(validated_data)


class AdminSessionCreateSerializer(serializers.Serializer):
    """Serializer for admin/bank supervisor to create session for a customer"""
    customer_email = serializers.EmailField(required=True)
    customer_phone = serializers.CharField(required=False, allow_blank=True)
    customer_first_name = serializers.CharField(required=False, allow_blank=True)
    customer_last_name = serializers.CharField(required=False, allow_blank=True)
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    application_id = serializers.CharField(required=False, allow_blank=True)
    imported_from_crm = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        # Check if customer exists by email
        customer_email = attrs.get('customer_email')
        try:
            customer = User.objects.get(email=customer_email)
            attrs['customer'] = customer
        except User.DoesNotExist:
            # Customer doesn't exist, we'll need to create one
            # Require first_name and last_name for new customers
            if not attrs.get('customer_first_name') or not attrs.get('customer_last_name'):
                raise serializers.ValidationError({
                    'customer_first_name': 'First name is required for new customers',
                    'customer_last_name': 'Last name is required for new customers'
                })
            attrs['customer'] = None

        return attrs

    def create(self, validated_data):
        customer = validated_data.get('customer')
        customer_created = False
        temp_password = None
        application_id = validated_data.get('application_id')
        imported_from_crm = validated_data.get('imported_from_crm', False)

        # Create customer if doesn't exist
        if customer is None:
            import secrets
            import string

            # Generate a random password for the customer
            alphabet = string.ascii_letters + string.digits + string.punctuation
            temp_password = ''.join(secrets.choice(alphabet) for _ in range(16))

            customer = User.objects.create_user(
                email=validated_data['customer_email'],
                password=temp_password,
                phone=validated_data.get('customer_phone', ''),
                first_name=validated_data['customer_first_name'],
                last_name=validated_data['customer_last_name'],
                role=UserRole.CUSTOMER,
                is_active=True,
                application_id=application_id or None,
                imported_from_crm=imported_from_crm or bool(application_id)
            )
            customer_created = True
        else:
            # Update existing customer with application_id if provided
            if application_id:
                customer.application_id = application_id
            if imported_from_crm or application_id:
                customer.imported_from_crm = True
            customer.save(update_fields=['application_id', 'imported_from_crm'])

        # Create session
        session = Session.objects.create(
            customer=customer,
            status=SessionStatus.SCHEDULED,
            scheduled_at=validated_data.get('scheduled_at')
        )

        # Store metadata for response
        session._customer_created = customer_created
        session._temp_password = temp_password

        return session


class SessionListSerializer(serializers.ModelSerializer):
    """Serializer for listing sessions"""
    customer = UserMinimalSerializer(read_only=True)
    bank_officer = UserMinimalSerializer(read_only=True)
    duration_seconds = serializers.ReadOnlyField()
    reference_number = serializers.ReadOnlyField()
    
    class Meta:
        model = Session
        fields = [
            'id', 'reference_number', 'customer', 'bank_officer', 'status', 'scheduled_at',
            'started_at', 'ended_at', 'duration_seconds', 'attempt_number',
            'consent_given', 'consent_timestamp',
            'phrase_verified', 'movement_verified', 'id_verified', 'face_matched', 'photo_captured', 'recording_captured',
            'created_at'
        ]


class SessionDetailSerializer(serializers.ModelSerializer):
    """Detailed session serializer"""
    customer = CustomerDetailSerializer(read_only=True)
    bank_officer = UserMinimalSerializer(read_only=True)
    decision_by = UserMinimalSerializer(read_only=True)
    duration_seconds = serializers.ReadOnlyField()
    reference_number = serializers.ReadOnlyField()
    
    class Meta:
        model = Session
        fields = [
            'id', 'reference_number', 'customer', 'bank_officer', 'status', 'scheduled_at',
            'started_at', 'ended_at', 'duration_seconds',
            'customer_latitude', 'customer_longitude', 'customer_ip_address',
            'customer_user_agent', 'customer_device_info',
            'officer_latitude', 'officer_longitude', 'officer_ip_address',
            'consent_given', 'consent_timestamp', 'consent_text',
            'phrase_verified', 'movement_verified', 'id_verified', 'face_matched', 'face_match_score', 'photo_captured', 'recording_captured',
            'decision', 'decision_by', 'decision_at', 'decision_reason',
            'video_quality', 'connection_stable', 'attempt_number',
            'notes', 'metadata', 'created_at', 'updated_at', 'current_step', 'pan_captured', 'face_match_score'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SessionConsentSerializer(serializers.Serializer):
    """Serializer for recording consent"""
    consent_given = serializers.BooleanField(required=True)
    consent_text = serializers.CharField(required=True)
    latitude = serializers.DecimalField(max_digits=10, decimal_places=8, required=False)
    longitude = serializers.DecimalField(max_digits=11, decimal_places=8, required=False)
    ip_address = serializers.IPAddressField(required=False, allow_null=True)


class SessionStartSerializer(serializers.Serializer):
    """Serializer for starting a session"""
    latitude = serializers.DecimalField(max_digits=10, decimal_places=8, required=False)
    longitude = serializers.DecimalField(max_digits=11, decimal_places=8, required=False)


class SessionDecisionSerializer(serializers.Serializer):
    """Serializer for session decision"""
    decision = serializers.ChoiceField(choices=['APPROVED', 'REJECTED'])
    reason = serializers.CharField(required=False, allow_blank=True)


class SessionLocationUpdateSerializer(serializers.Serializer):
    """Serializer for updating session location"""
    latitude = serializers.DecimalField(max_digits=10, decimal_places=8)
    longitude = serializers.DecimalField(max_digits=11, decimal_places=8)
    ip_address = serializers.IPAddressField(required=False)


class SessionQueueSerializer(serializers.ModelSerializer):
    """Serializer for session queue (bank officer view)"""
    customer = UserMinimalSerializer(read_only=True)
    wait_time_minutes = serializers.SerializerMethodField()
    
    class Meta:
        model = Session
        fields = [
            'id', 'customer', 'status', 'scheduled_at', 'attempt_number',
            'wait_time_minutes', 'created_at'
        ]

    def get_wait_time_minutes(self, obj):
        from django.utils import timezone
        if obj.scheduled_at:
            delta = timezone.now() - obj.scheduled_at
            return int(delta.total_seconds() / 60)
        return 0


class OTPVerifySerializer(serializers.Serializer):
    """Serializer for OTP verification"""
    otp_code = serializers.CharField(required=True, min_length=6, max_length=6)


class OTPResendSerializer(serializers.Serializer):
    """Serializer for OTP resend request"""
    email = serializers.EmailField(required=True)


class PublicSessionConsentSerializer(serializers.Serializer):
    """Serializer for recording consent via OTP access (includes access_token)"""
    consent_given = serializers.BooleanField(required=True)
    consent_text = serializers.CharField(required=True)
    latitude = serializers.DecimalField(max_digits=10, decimal_places=8, required=False)
    longitude = serializers.DecimalField(max_digits=11, decimal_places=8, required=False)
    ip_address = serializers.IPAddressField(required=False, allow_null=True)
    access_token = serializers.CharField(required=False)  # Can also be in header


class CustomerSessionCheckSerializer(serializers.Serializer):
    """Serializer for checking existing customer sessions"""
    email = serializers.EmailField(required=True)


class DLPCustomerSearchSerializer(serializers.Serializer):
    """Serializer for searching customers in DLP2 database"""
    search_query = serializers.CharField(required=True, min_length=2, max_length=100)
    search_type = serializers.ChoiceField(
        required=False,
        choices=['mobile', 'email'],
        default='email'
    )


class SessionActionLogSerializer(serializers.ModelSerializer):
    """Serializer for session action logs"""
    
    class Meta:
        model = SessionActionLog
        fields = ['id', 'session', 'action', 'description', 'metadata', 'created_at']
        read_only_fields = ['id', 'created_at']

