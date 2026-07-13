"""
User Models for VideoKYC - RBI Compliant
"""
import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    """User roles for VideoKYC system"""
    CUSTOMER = 'CUSTOMER', 'Customer'
    BANK_OFFICER = 'BANK_OFFICER', 'Bank Officer'
    BANK_SUPERVISOR = 'BANK_SUPERVISOR', 'Bank Supervisor'
    ADMIN = 'ADMIN', 'Administrator'


class UserManager(BaseUserManager):
    """Custom user manager for VideoKYC"""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', UserRole.ADMIN)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User Model for VideoKYC with RBI compliance fields
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    
    # Personal Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    
    # Role-based access
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CUSTOMER
    )
    
    # Bank Officer specific fields
    employee_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    branch_code = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    
    # KYC specific fields for customers
    pan_number = models.CharField(max_length=10, blank=True, null=True)
    aadhaar_last_four = models.CharField(max_length=4, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    
    # CRM Import fields
    application_id = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    imported_from_crm = models.BooleanField(default=False)
    
    # DMS document IDs (from CRM Next document storage)
    dms_selfie_id = models.CharField(max_length=100, blank=True, null=True)
    dms_pan_id = models.CharField(max_length=100, blank=True, null=True)
    dms_recording_id = models.CharField(max_length=100, blank=True, null=True)
    
    # Status fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    is_kyc_complete = models.BooleanField(default=False)
    
    # Security fields
    failed_login_attempts = models.IntegerField(default=0)
    last_failed_login = models.DateTimeField(null=True, blank=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)
    must_change_password = models.BooleanField(default=False)
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'self', on_delete=models.SET_NULL, 
        null=True, blank=True, 
        related_name='created_users'
    )
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} ({self.role})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def is_bank_user(self):
        return self.role in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR, UserRole.ADMIN]

    def can_conduct_kyc(self):
        return self.role in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR, UserRole.ADMIN]

    def can_approve_kyc(self):
        return self.role in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR, UserRole.ADMIN]

    def can_view_recordings(self):
        return self.role in [UserRole.BANK_SUPERVISOR, UserRole.ADMIN]

    def increment_failed_login(self):
        self.failed_login_attempts += 1
        self.last_failed_login = timezone.now()
        self.save(update_fields=['failed_login_attempts', 'last_failed_login'])

    def reset_failed_login(self):
        self.failed_login_attempts = 0
        self.last_failed_login = None
        self.save(update_fields=['failed_login_attempts', 'last_failed_login'])

