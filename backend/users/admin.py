"""
User Admin for VideoKYC
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'full_name', 'role', 'is_active', 'is_verified', 'created_at']
    list_filter = ['role', 'is_active', 'is_verified', 'is_kyc_complete']
    search_fields = ['email', 'first_name', 'last_name', 'employee_id']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'phone', 'date_of_birth')}),
        ('Role & Department', {'fields': ('role', 'employee_id', 'branch_code', 'department')}),
        ('KYC Info', {'fields': ('pan_number', 'aadhaar_last_four', 'address', 'city', 'state', 'pincode')}),
        ('Status', {'fields': ('is_active', 'is_staff', 'is_verified', 'is_kyc_complete')}),
        ('Security', {'fields': ('failed_login_attempts', 'last_failed_login', 'must_change_password')}),
        ('Permissions', {'fields': ('is_superuser', 'groups', 'user_permissions')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'first_name', 'last_name', 'role'),
        }),
    )

