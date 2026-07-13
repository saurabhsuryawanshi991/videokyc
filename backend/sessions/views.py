"""
Session Views for VideoKYC
"""
from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.contrib.auth import get_user_model

from .models import Session, SessionStatus, SessionOTP, SessionActionLog
from .serializers import (
    SessionCreateSerializer,
    AdminSessionCreateSerializer,
    SessionListSerializer,
    SessionDetailSerializer,
    SessionConsentSerializer,
    SessionStartSerializer,
    SessionDecisionSerializer,
    SessionQueueSerializer,
    SessionLocationUpdateSerializer,
    OTPVerifySerializer,
    OTPResendSerializer,
    PublicSessionConsentSerializer,
    CustomerSessionCheckSerializer,
    DLPCustomerSearchSerializer,
    SessionActionLogSerializer,
)
from users.permissions import IsBankUser, CanConductKYC, IsOwnerOrBankUser, IsAdmin
from users.models import UserRole
from audit.utils import log_audit
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

User = get_user_model()


class SessionCreateView(generics.CreateAPIView):
    """Create a new KYC session (Customer or Bank Officer creating for themselves)"""
    serializer_class = SessionCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()

        log_audit(
            request=request,
            action='SESSION_CREATED',
            user=request.user,
            session=session,
            metadata={'session_id': str(session.id)}
        )

        return Response({
            'success': True,
            'message': 'KYC session created successfully',
            'session': SessionDetailSerializer(session).data
        }, status=status.HTTP_201_CREATED)


class AdminSessionCreateView(generics.CreateAPIView):
    """Create a new KYC session for a customer (Admin/Bank Supervisor only)"""
    serializer_class = AdminSessionCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        # Check if user has permission to create sessions for others
        if request.user.role not in [UserRole.ADMIN, UserRole.BANK_SUPERVISOR]:
            return Response({
                'success': False,
                'message': 'Only admins and bank supervisors can create sessions for customers'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()

        # Get metadata from session object
        customer_created = getattr(session, '_customer_created', False)
        temp_password = getattr(session, '_temp_password', None)

        # Generate OTP and send email
        from .email_service import send_session_invitation_email
        otp = SessionOTP.generate_otp(session, session.customer.email)
        email_sent = send_session_invitation_email(session, otp)

        log_audit(
            request=request,
            action='SESSION_CREATED_BY_ADMIN',
            user=request.user,
            session=session,
            metadata={
                'session_id': str(session.id),
                'customer_id': str(session.customer.id),
                'customer_email': session.customer.email,
                'created_by': request.user.email,
                'customer_created': customer_created,
                'email_sent': email_sent,
                'otp_generated': True
            }
        )

        response_data = {
            'success': True,
            'message': 'KYC session created successfully. Email with OTP sent to customer.',
            'session': SessionDetailSerializer(session).data,
            'customer_created': customer_created,
            'email_sent': email_sent,
            'otp_expires_in_minutes': 30
        }

        # Include temporary password if customer was just created
        if customer_created and temp_password:
            response_data['temporary_password'] = temp_password
            response_data['message'] = 'KYC session created successfully. New customer account created. Email with OTP sent to customer.'

        return Response(response_data, status=status.HTTP_201_CREATED)





class SessionListView(generics.ListAPIView):
    """List sessions based on user role"""
    serializer_class = SessionListSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user

        print(user, 'the user making the request for session list')  # Debug: Print user info

        queryset = Session.objects.filter(bank_officer=user)
        
        print(queryset, 'initial queryset')  # Debug: Print initial queryset
        
        # Handle search query
        search_query = self.request.query_params.get('search')
        print('Search query received:', search_query)
        if search_query:
            queryset = queryset.filter(
                Q(customer__email__icontains=search_query) |
                Q(customer__phone__icontains=search_query)
            )
            print('Filtered queryset count:', queryset.count())
        
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.select_related('customer', 'bank_officer')


class SessionQueueView(generics.ListAPIView):
    """Get queue of waiting sessions (Bank Officer)"""
    serializer_class = SessionQueueSerializer
    permission_classes = [IsAuthenticated, CanConductKYC]

    def get_queryset(self):
        return Session.objects.filter(
            status__in=[SessionStatus.SCHEDULED, SessionStatus.WAITING]
        ).select_related('customer').order_by('scheduled_at')


class SessionDetailView(generics.RetrieveUpdateAPIView):
    """Get session details and update session fields"""
    serializer_class = SessionDetailSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrBankUser]
    queryset = Session.objects.all()

    def patch(self, request, *args, **kwargs):
        """Partially update session fields like recording_captured"""
        instance = self.get_object()
        
        # Only allow specific fields to be updated
        allowed_fields = ['recording_captured', 'photo_captured', 'pan_captured']
        update_data = {}
        
        for field in allowed_fields:
            if field in request.data:
                update_data[field] = request.data[field]
        
        if not update_data:
            return Response(
                {'error': 'No valid fields to update. Allowed fields: recording_captured, photo_captured'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        for field, value in update_data.items():
            setattr(instance, field, value)
        instance.save()
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class SessionConsentView(views.APIView):
    """Record customer consent"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        session = get_object_or_404(Session, pk=pk, customer=request.user)
        serializer = SessionConsentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session.consent_given = serializer.validated_data['consent_given']
        session.consent_text = serializer.validated_data['consent_text']
        session.consent_timestamp = timezone.now()
        
        if serializer.validated_data.get('latitude'):
            session.customer_latitude = serializer.validated_data['latitude']
        if serializer.validated_data.get('longitude'):
            session.customer_longitude = serializer.validated_data['longitude']
        
        # IP address from frontend (WebRTC) or fallback to HTTP request
        ip_from_frontend = serializer.validated_data.get('ip_address')
        ip_from_request = get_client_ip(request)
        
        if ip_from_frontend:
            session.customer_ip_address = ip_from_frontend
            print(f"IP from frontend (WebRTC): {ip_from_frontend}")
        else:
            session.customer_ip_address = ip_from_request
            print(f"IP from HTTP request: {ip_from_request}")
        
        session.status = SessionStatus.WAITING
        session.save()
        
        # Create action log for consent
        if session.consent_given:
            SessionActionLog.objects.create(
                session=session,
                action='CONSENT_GIVEN',
                description='Customer gave consent for video KYC',
                metadata={'timestamp': str(session.consent_timestamp)}
            )
        
        log_audit(
            request=request,
            action='CONSENT_RECORDED',
            user=request.user,
            session=session,
            metadata={
                'consent_given': session.consent_given,
                'timestamp': str(session.consent_timestamp)
            }
        )
        
        return Response({
            'success': True,
            'message': 'Consent recorded successfully',
            'session': SessionDetailSerializer(session).data
        })


class SessionStartView(views.APIView):
    """Start a KYC session (Bank Officer)"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    print("atlease the metheod is being called")

    def post(self, request, pk):
        session = get_object_or_404(
            Session, pk=pk, 
            status__in=[SessionStatus.WAITING, SessionStatus.IN_PROGRESS,SessionStatus.SCHEDULED]
        )
        
        # Check if consent has been given
        if not session.consent_given:
            return Response({
                'success': False,
                'message': 'Cannot start session: Customer has not given consent yet'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = SessionStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session.start_session(request.user)
        
        if serializer.validated_data.get('latitude'):
            session.officer_latitude = serializer.validated_data['latitude']
        if serializer.validated_data.get('longitude'):
            session.officer_longitude = serializer.validated_data['longitude']
        
        # Get officer IP
        session.officer_ip_address = get_client_ip(request)
        session.save()
        
        # Create action log for session start
        log1 = SessionActionLog.objects.create(
            session=session,
            action='SESSION_STARTED',
            description='Session started by bank officer',
            metadata={'officer_id': str(request.user.id)}
        )

        print("SESSION_STARTED log ID:", log1.id)
        
        log_audit(
            request=request,
            action='SESSION_STARTED',
            user=request.user,
            session=session,
            metadata={
                'officer_id': str(request.user.id),
                'started_at': str(session.started_at)
            }
        )
        
        return Response({
            'success': True,
            'message': 'Session started successfully',
            'session': SessionDetailSerializer(session).data
        })


class SessionEndView(views.APIView):
    """End a KYC session"""
    permission_classes = [IsAuthenticated, CanConductKYC]

    def post(self, request, pk):
        session = get_object_or_404(
            Session, pk=pk, 
            status=SessionStatus.IN_PROGRESS,
            bank_officer=request.user
        )
        
        session.end_session()
        
        # Create action logs
        SessionActionLog.objects.create(
            session=session,
            action='CALL_ENDED',
            description='Video call ended',
            metadata={'officer_id': str(request.user.id)}
        )
        
        SessionActionLog.objects.create(
            session=session,
            action='SESSION_ENDED',
            description='Session ended by bank officer',
            metadata={'officer_id': str(request.user.id)}
        )
        
        log_audit(
            request=request,
            action='SESSION_ENDED',
            user=request.user,
            session=session,
            metadata={'ended_at': str(session.ended_at)}
        )
        
        return Response({
            'success': True,
            'message': 'Session ended successfully',
            'session': SessionDetailSerializer(session).data
        })


def get_client_ip(request):
    """Get client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


class OTPVerifyView(views.APIView):
    """Verify OTP and return access token for session (Public - no auth required)"""
    permission_classes = [AllowAny]

    def post(self, request, pk):
        print(request , 'my data request is very clear now')
        session = get_object_or_404(Session, pk=pk)
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        otp_code = serializer.validated_data['otp_code']

        # DEMO MODE: Accept 123456 as demo OTP
        if otp_code == '123456':
            # Always create a fresh demo OTP for 123456 to avoid conflicts with existing OTPs
            # First invalidate any existing demo OTPs for this session
            SessionOTP.objects.filter(
                session=session,
                otp_code='123456',
                is_used=False
            ).update(is_used=True)
            
            # Create a new demo OTP entry
            otp = SessionOTP.objects.create(
                session=session,
                email=session.customer.email,
                otp_code='123456',
                expires_at=timezone.now() + timezone.timedelta(hours=2)
            )
            
            print(session.customer.id, 'mysessioncustomerdetails')

            # Verify the demo OTP
            if otp.verify('123456'):
                log_audit(
                    request=request,
                    action='OTP_VERIFIED_DEMO',
                    user=session.customer,
                    session=session,
                    metadata={
                        'session_id': str(session.id),
                        'ip_address': get_client_ip(request),
                        'demo_mode': True
                    }
                )
                
                return Response({
                    'success': True,
                    'message': 'OTP verified successfully (Demo Mode)',
                    'access_token': otp.access_token,
                    'expires_at': otp.access_token_expires_at.isoformat(),
                    'session': {
                        'id': str(session.id),
                        'status': session.status,
                        'customer_name': f"{session.customer.first_name} {session.customer.last_name}",
                    }
                })

        # Find valid OTP for this session
        try:
            otp = SessionOTP.objects.filter(
                session=session,
                email=session.customer.email,
                is_used=False,
                is_locked=False
            ).latest('created_at')
        except SessionOTP.DoesNotExist:
            return Response({
                'success': False,
                'message': 'No valid OTP found for this session. Please request a new OTP.'
            }, status=status.HTTP_400_BAD_REQUEST)

        if otp.is_expired:
            return Response({
                'success': False,
                'message': 'OTP has expired. Please request a new OTP.'
            }, status=status.HTTP_400_BAD_REQUEST)

        if otp.is_locked:
            return Response({
                'success': False,
                'message': 'OTP is locked due to too many failed attempts. Please request a new OTP.'
            }, status=status.HTTP_400_BAD_REQUEST)

        if not otp.verify(otp_code):
            remaining_attempts = otp.max_attempts - otp.attempts
            return Response({
                'success': False,
                'message': f'Invalid OTP. {remaining_attempts} attempts remaining.',
                'attempts_remaining': remaining_attempts
            }, status=status.HTTP_400_BAD_REQUEST)

        # OTP verified successfully
        log_audit(
            request=request,
            action='OTP_VERIFIED',
            user=session.customer,
            session=session,
            metadata={
                'session_id': str(session.id),
                'ip_address': get_client_ip(request)
            }
        )

        return Response({
            'success': True,
            'message': 'OTP verified successfully',
            'access_token': otp.access_token,
            'expires_at': otp.access_token_expires_at.isoformat(),
            'session': {
                'id': str(session.id),
                'status': session.status,
                'customer_name': f"{session.customer.first_name} {session.customer.last_name}",
            }
        })


class OTPResendView(views.APIView):
    """Resend OTP for a session (Public - no auth required)"""
    permission_classes = [AllowAny]

    def post(self, request, pk):
        session = get_object_or_404(Session, pk=pk)
        serializer = OTPResendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']

        # Verify email matches session customer
        if email.lower() != session.customer.email.lower():
            return Response({
                'success': False,
                'message': 'Email does not match the session customer'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Generate new OTP
        otp = SessionOTP.generate_otp(session, email)

        # Send email
        from .email_service import send_otp_resend_email
        email_sent = send_otp_resend_email(session, otp)

        log_audit(
            request=request,
            action='OTP_RESENT',
            user=session.customer,
            session=session,
            metadata={
                'session_id': str(session.id),
                'email_sent': email_sent
            }
        )

        return Response({
            'success': True,
            'message': 'A new OTP has been sent to your email',
            'expires_in_minutes': 30
        })


class PublicSessionDetailView(views.APIView):
    """Get session details using access token (Public - no auth required)"""
    permission_classes = [AllowAny]

    def get(self, request, pk):
        # Get access token from header or query param
        access_token = request.headers.get('X-Session-Token') or request.query_params.get('token')

        if not access_token:
            return Response({
                'success': False,
                'message': 'Access token required'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # Verify token
        session = SessionOTP.verify_access_token(access_token)

        if not session or str(session.id) != str(pk):
            return Response({
                'success': False,
                'message': 'Invalid or expired access token'
            }, status=status.HTTP_401_UNAUTHORIZED)

        return Response({
            'success': True,
            'session': SessionDetailSerializer(session).data
        })


class PublicSessionConsentView(views.APIView):
    """Record consent using access token (Public - no auth required)"""
    permission_classes = [AllowAny]

    def post(self, request, pk):
        # Get access token from header
        access_token = request.headers.get('X-Session-Token') or request.data.get('access_token')

        if not access_token:
            return Response({
                'success': False,
                'message': 'Access token required'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # Verify token
        session = SessionOTP.verify_access_token(access_token)

        if not session or str(session.id) != str(pk):
            return Response({
                'success': False,
                'message': 'Invalid or expired access token'
            }, status=status.HTTP_401_UNAUTHORIZED)

        serializer = PublicSessionConsentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session.consent_given = serializer.validated_data['consent_given']
        session.consent_text = serializer.validated_data['consent_text']
        session.current_step = "PHOTO"
        session.consent_timestamp = timezone.now()

        if serializer.validated_data.get('latitude'):
            session.customer_latitude = serializer.validated_data['latitude']
        if serializer.validated_data.get('longitude'):
            session.customer_longitude = serializer.validated_data['longitude']

        # IP address from frontend (WebRTC) or fallback to HTTP request
        ip_from_frontend = serializer.validated_data.get('ip_address')
        ip_from_request = get_client_ip(request)
        
        if ip_from_frontend:
            session.customer_ip_address = ip_from_frontend
            print(f"IP from frontend (WebRTC): {ip_from_frontend}")
        else:
            session.customer_ip_address = ip_from_request
            print(f"IP from HTTP request: {ip_from_request}")
        
        session.status = SessionStatus.WAITING

        session.save()

        channel_layer = get_channel_layer()
        
        async_to_sync(channel_layer.group_send)(
            f"kyc_{session.id}",
            {
                "type": "SESSION_STEP_UPDATED",
                "current_step": "PHOTO",
                "session": {
                    "consent_given": True,
                    "current_step": "PHOTO"
                }
            }
        )

        log_audit(
            request=request,
            action='CONSENT_RECORDED_VIA_OTP',
            user=session.customer,
            session=session,
            metadata={
                'consent_given': session.consent_given,
                'timestamp': str(session.consent_timestamp)
            }
        )

        return Response({
            'success': True,
            'message': 'Consent recorded successfully',
            'session': SessionDetailSerializer(session).data
        })


class CustomerSessionCheckView(views.APIView):
    """Check if customer has existing sessions (Admin/Bank Supervisor)"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Check if user has permission
        if request.user.role not in [UserRole.ADMIN, UserRole.BANK_SUPERVISOR, UserRole.BANK_OFFICER]:
            return Response({
                'success': False,
                'message': 'You do not have permission to check customer sessions'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = CustomerSessionCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']

        # Find customer by email
        try:
            customer = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({
                'success': True,
                'customer_exists': False,
                'existing_sessions': [],
                'message': 'Customer does not exist'
            })

        # Get active/pending sessions for this customer
        active_statuses = [
            SessionStatus.SCHEDULED,
            SessionStatus.WAITING,
            SessionStatus.IN_PROGRESS,
            SessionStatus.VERIFICATION_PENDING
        ]

        existing_sessions = Session.objects.filter(
            customer=customer,
            status__in=active_statuses
        ).select_related('bank_officer').order_by('-created_at')

        sessions_data = []
        for session in existing_sessions:
            sessions_data.append({
                'id': str(session.id),
                'status': session.status,
                'scheduled_at': session.scheduled_at.isoformat() if session.scheduled_at else None,
                'started_at': session.started_at.isoformat() if session.started_at else None,
                'created_at': session.created_at.isoformat(),
                'bank_officer': f"{session.bank_officer.first_name} {session.bank_officer.last_name}" if session.bank_officer else None,
            })

        # Get customer's KYC status
        kyc_status = {
            'is_kyc_complete': customer.is_kyc_complete,
            'is_verified': customer.is_verified,
        }

        return Response({
            'success': True,
            'customer_exists': True,
            'customer': {
                'id': str(customer.id),
                'email': customer.email,
                'first_name': customer.first_name,
                'last_name': customer.last_name,
                'phone': customer.phone,
                **kyc_status
            },
            'existing_sessions': sessions_data,
            'has_active_sessions': len(sessions_data) > 0,
            'message': f'Found {len(sessions_data)} active session(s) for this customer'
        })


class DLPCustomerSearchView(views.APIView):
    """Search customers in DLP2 external database (Admin/Bank Supervisor)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Check if user has permission
        if request.user.role not in [UserRole.ADMIN, UserRole.BANK_SUPERVISOR, UserRole.BANK_OFFICER]:
            return Response({
                'success': False,
                'message': 'You do not have permission to search customers'
            }, status=status.HTTP_403_FORBIDDEN)
        
        print(request.data , 'my datahfhhrhrhrhrh')

        serializer = DLPCustomerSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        print(serializer.validated_data, 'my validated data serialise')

        search_query = serializer.validated_data['search_query']
        search_type = serializer.validated_data.get('search_type', 'email')

        # Get origin from request headers for database selection
        origin = request.headers.get('Origin') or request.META.get('HTTP_ORIGIN', '')
        
        try:
            from .dlp2_service import search_customers_from_dlp2
            
            customers = search_customers_from_dlp2(search_query, origin, search_type)
            
            return Response({
                'success': True,
                'customers': customers,
                'count': len(customers),
                'message': f'Found {len(customers)} customer(s)'
            })
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"DLP2 search error: {str(e)}")
            return Response({
                'success': False,
                'customers': [],
                'count': 0,
                'message': f'Error searching customers: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BulkImportDLPCustomersView(views.APIView):
    """
    Import customers from DLP2 into SQLite by assigntoid.
    POST with optional body: {"assignto_ids": [4594, 4578, 4569, 4573]}
    Uses the default list when body is omitted.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        loginid = request.data.get('email', None)

        from .dlp2_service import get_user_id_from_az_user

        user_id = get_user_id_from_az_user(loginid)

        DEFAULT_ASSIGNTO_IDS = [4594, 4578, 4569, 4573]

        assignto_ids = [user_id] if user_id else DEFAULT_ASSIGNTO_IDS

        if request.user.role not in [UserRole.ADMIN, UserRole.BANK_SUPERVISOR]:
            return Response({
                'success': False,
                'message': 'Only admins and bank supervisors can import customers'
            }, status=status.HTTP_403_FORBIDDEN)

        # assignto_ids = request.data.get('assignto_ids', self.DEFAULT_ASSIGNTO_IDS)
        if not isinstance(assignto_ids, list) or not assignto_ids:
            return Response({'success': False, 'message': 'assignto_ids must be a non-empty list'},
                            status=status.HTTP_400_BAD_REQUEST)

        origin = request.headers.get('Origin') or request.META.get('HTTP_ORIGIN', '')

        from .dlp2_service import fetch_customers_by_assignto
        customers = fetch_customers_by_assignto(assignto_ids, origin)

        if not customers:
            return Response({
                'success': False,
                'message': 'No customers found in DLP2 for the given assigntoid values or connection failed',
                'imported': 0,
                'updated': 0,
            })

        from .email_service import send_session_invitation_email

        active_statuses = [
            SessionStatus.SCHEDULED,
            SessionStatus.WAITING,
            SessionStatus.IN_PROGRESS,
            SessionStatus.VERIFICATION_PENDING,
        ]

        imported_count = 0
        updated_count = 0
        skipped_count = 0
        session_created_count = 0
        session_skipped_count = 0
        errors = []

        for c in customers:
            email = (c.get('email') or '').strip()
            first_name = (c.get('first_name') or '').strip()
            last_name = (c.get('last_name') or '').strip()
            mobile = (c.get('mobile') or '').strip()
            application_id = str(c.get('application_id') or '')

            if not email:
                continue

            # Skip only when ALL FOUR fields already match (AND condition)
            if User.objects.filter(
                email=email,
                phone=mobile,
                first_name=first_name,
                last_name=last_name,
            ).exists():
                skipped_count += 1
                # Still try to create a session for already-existing customers
                try:
                    existing_user = User.objects.get(email=email)
                    if not Session.objects.filter(customer=existing_user, bank_officer=request.user).exists():
                        session = Session.objects.create(
                            customer=existing_user,
                            bank_officer=request.user,
                            status=SessionStatus.SCHEDULED,
                            scheduled_at=None,
                        )
                        otp = SessionOTP.generate_otp(session, existing_user.email)
                        send_session_invitation_email(session, otp)
                        log_audit(
                            request=request,
                            action='SESSION_CREATED_BY_ADMIN',
                            user=request.user,
                            session=session,
                            metadata={
                                'session_id': str(session.id),
                                'customer_id': str(existing_user.id),
                                'customer_email': existing_user.email,
                                'created_by': request.user.email,
                                'bulk_import': True,
                            }
                        )
                        session_created_count += 1
                    else:
                        session_skipped_count += 1
                except Exception as e:
                    errors.append({'email': email, 'error': f'session error: {str(e)}'})
                continue

            try:
                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        'first_name': first_name,
                        'last_name': last_name,
                        'phone': mobile,
                        'application_id': application_id,
                        'role': UserRole.CUSTOMER,
                        'imported_from_crm': True,
                        'is_active': True,
                    }
                )
                if created:
                    user.set_unusable_password()
                    user.save(update_fields=['password'])
                    imported_count += 1
                else:
                    User.objects.filter(pk=user.pk).update(
                        first_name=first_name or user.first_name,
                        last_name=last_name or user.last_name,
                        phone=mobile or user.phone,
                        application_id=application_id or user.application_id,
                        imported_from_crm=True,
                    )
                    updated_count += 1

                # Create a KYC session for this customer if none is active
                if not Session.objects.filter(customer=user, bank_officer=request.user, status__in=active_statuses).exists():
                    session = Session.objects.create(
                        customer=user,
                        bank_officer=request.user,
                        status=SessionStatus.SCHEDULED,
                        scheduled_at=None,
                    )
                    otp = SessionOTP.generate_otp(session, user.email)
                    send_session_invitation_email(session, otp)
                    log_audit(
                        request=request,
                        action='SESSION_CREATED_BY_ADMIN',
                        user=request.user,
                        session=session,
                        metadata={
                            'session_id': str(session.id),
                            'customer_id': str(user.id),
                            'customer_email': user.email,
                            'created_by': request.user.email,
                            'bulk_import': True,
                        }
                    )
                    session_created_count += 1
                else:
                    session_skipped_count += 1

            except Exception as e:
                errors.append({'email': email, 'error': str(e)})

        return Response({
            'success': True,
            'message': (
                f'Import complete: {imported_count} new, {updated_count} updated, {skipped_count} skipped. '
                f'Sessions: {session_created_count} created, {session_skipped_count} already had active session.'
            ),
            'imported': imported_count,
            'updated': updated_count,
            'skipped': skipped_count,
            'total_from_dlp2': len(customers),
            'sessions_created': session_created_count,
            'sessions_skipped': session_skipped_count,
            'errors': errors,
        })


class SessionActionLogView(generics.ListAPIView):
    """Get action logs for a session"""
    serializer_class = SessionActionLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        session_id = self.kwargs.get('pk')
        import logging
        logger = logging.getLogger(__name__)
        print(f'Fetching action logs for session: {session_id}')
        logger.info(f'Fetching action logs for session: {session_id}')
        logs = SessionActionLog.objects.filter(
            session_id=session_id
        ).exclude(
            action="SESSION_STARTED"
        ).order_by('-created_at')  # Chronological order for timeline
        print(f'Found {logs.count()} action logs for session: {session_id}')
        logger.info(f'Found {logs.count()} action logs for session: {session_id}')
        return logs


class SessionActionLogCreateView(views.APIView):
    """Create a new action log for a session"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        session = get_object_or_404(Session, id=pk)
        action = request.data.get('action')
        description = request.data.get('description', '')
        metadata = request.data.get('metadata', {})
        
        if not action:
            return Response({'success': False, 'message': 'action is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate action type
        if action not in SessionActionLog.ACTION_TYPES:
            return Response(
                {'success': False, 'message': f'Invalid action type. Valid types: {list(SessionActionLog.ACTION_TYPES.keys())}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        action_log = SessionActionLog.objects.create(
            session=session,
            action=action,
            description=description,
            metadata=metadata
        )
        
        return Response({
            'success': True,
            'message': 'Action logged successfully',
            'log_id': str(action_log.id)
        }, status=status.HTTP_201_CREATED)

