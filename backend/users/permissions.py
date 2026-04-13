"""
Custom Permissions for VideoKYC
"""
from rest_framework import permissions
from .models import UserRole


class IsAdmin(permissions.BasePermission):
    """Allow access only to admin users"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == UserRole.ADMIN
        )


class IsBankUser(permissions.BasePermission):
    """Allow access only to bank users (officer, supervisor, admin)"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.is_bank_user()
        )


class IsBankOfficer(permissions.BasePermission):
    """Allow access only to bank officers"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role in [UserRole.BANK_OFFICER, UserRole.BANK_SUPERVISOR]
        )


class IsBankSupervisor(permissions.BasePermission):
    """Allow access only to bank supervisors"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == UserRole.BANK_SUPERVISOR
        )


class IsCustomer(permissions.BasePermission):
    """Allow access only to customers"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == UserRole.CUSTOMER
        )


class CanConductKYC(permissions.BasePermission):
    """Allow access only to users who can conduct KYC"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.can_conduct_kyc()
        )


class CanViewRecordings(permissions.BasePermission):
    """Allow access only to users who can view recordings"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.can_view_recordings()
        )


class IsOwnerOrBankUser(permissions.BasePermission):
    """Allow access to owner of resource or bank users"""
    
    def has_object_permission(self, request, view, obj):
        # Bank users can access any object
        if request.user.is_bank_user():
            return True
        
        # Check if user is owner
        if hasattr(obj, 'customer'):
            return obj.customer == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False

