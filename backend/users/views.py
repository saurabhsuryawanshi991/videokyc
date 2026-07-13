"""
User Views for VideoKYC
"""
from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.utils import timezone

from .serializers import (
    CustomTokenObtainPairSerializer,
    UserSerializer,
    UserCreateSerializer,
    BankOfficerCreateSerializer,
    CustomerDetailSerializer,
    PasswordChangeSerializer,
    UserMinimalSerializer,
)
from .permissions import IsAdmin, IsBankUser
from audit.utils import log_audit
from sessions.models import SessionOTP

User = get_user_model()


class CustomTokenObtainPairView(TokenObtainPairView):
    """Custom JWT login view"""
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        if response.status_code == 200:
            # Log successful login
            log_audit(
                request=request,
                action='USER_LOGIN',
                user=User.objects.get(email=request.data.get('email')),
                metadata={'email': request.data.get('email')}
            )
        
        return response


class UserRegisterView(generics.CreateAPIView):
    """Customer registration endpoint"""
    serializer_class = UserCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        log_audit(
            request=request,
            action='USER_REGISTER',
            user=user,
            metadata={'email': user.email, 'role': user.role}
        )
        
        # Generate tokens for immediate login
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'success': True,
            'message': 'Registration successful',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class BankOfficerRegisterView(generics.CreateAPIView):
    """Bank officer registration - Admin only"""
    serializer_class = BankOfficerCreateSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save(created_by=request.user)
        
        log_audit(
            request=request,
            action='BANK_OFFICER_CREATED',
            user=request.user,
            metadata={
                'new_officer_id': str(user.id),
                'email': user.email,
                'employee_id': user.employee_id
            }
        )
        
        return Response({
            'success': True,
            'message': 'Bank officer created successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """User profile view and update"""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        
        log_audit(
            request=request,
            action='PROFILE_UPDATE',
            user=request.user,
            metadata={'updated_fields': list(request.data.keys())}
        )
        
        return response


class PasswordChangeView(views.APIView):
    """Change password endpoint"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({
                'success': False,
                'message': 'Current password is incorrect'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        user.set_password(serializer.validated_data['new_password'])
        user.password_changed_at = timezone.now()
        user.must_change_password = False
        user.save()
        
        log_audit(
            request=request,
            action='PASSWORD_CHANGED',
            user=user,
            metadata={}
        )
        
        return Response({
            'success': True,
            'message': 'Password changed successfully'
        })

class ChangeMobileNumberView(views.APIView):
    """Change mobile number endpoint (supports JWT auth or session token)"""
    
    permission_classes = [AllowAny]  # Will manually handle auth

    def post(self, request):
        # Support both JWT authenticated users and session token (public flow)
        user = request.user if request.user.is_authenticated else None
        
        # If not authenticated via JWT, check for session token
        if not user:
            access_token = request.headers.get('X-Session-Token') or request.data.get('access_token')
            if not access_token:
                return Response({
                    'success': False,
                    'message': 'Authentication required'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            session = SessionOTP.verify_access_token(access_token)
            if not session:
                return Response({
                    'success': False,
                    'message': 'Invalid or expired session token'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            user = session.customer
        
        new_phone = request.data.get('new_phone')
        if not new_phone:
            return Response({
                'success': False,
                'message': 'New phone number is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        old_phone = user.phone
        user.phone = new_phone
        user.save()
        
        log_audit(
            request=request,
            action='MOBILE_NUMBER_CHANGED',
            user=user,
            metadata={'old_phone': old_phone, 'new_phone': new_phone}
        )
        
        return Response({
            'success': True,
            'message': 'Mobile number changed successfully'
        })

class UserLogoutView(views.APIView):
    """Logout and blacklist refresh token"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            
            log_audit(
                request=request,
                action='USER_LOGOUT',
                user=request.user,
                metadata={}
            )
            
            return Response({
                'success': True,
                'message': 'Logged out successfully'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

