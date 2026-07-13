"""
User URLs for VideoKYC
"""
from django.urls import path
from .views import (
    ChangeMobileNumberView,
    CustomTokenObtainPairView,
    UserRegisterView,
    BankOfficerRegisterView,
    UserProfileView,
    PasswordChangeView,
    UserLogoutView,
)

app_name = 'users'

urlpatterns = [
    path('login/', CustomTokenObtainPairView.as_view(), name='login'),
    path('register/', UserRegisterView.as_view(), name='register'),
    path('register/bank-officer/', BankOfficerRegisterView.as_view(), name='register-bank-officer'),
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('password/change/', PasswordChangeView.as_view(), name='password-change'),
    path('logout/', UserLogoutView.as_view(), name='logout'),
    path('change-mobile/', ChangeMobileNumberView.as_view(), name='change-mobile'),
]

