"""
Session URLs for VideoKYC
"""
from django.urls import path
from .views import (
    SessionCreateView,
    AdminSessionCreateView,
    SessionListView,
    SessionQueueView,
    SessionDetailView,
    SessionConsentView,
    SessionStartView,
    SessionEndView,
    OTPVerifyView,
    OTPResendView,
    PublicSessionDetailView,
    PublicSessionConsentView,
    CustomerSessionCheckView,
    DLPCustomerSearchView,
    BulkImportDLPCustomersView,
    SessionActionLogView,
    SessionActionLogCreateView,
)
from .views_decision import (
    SessionDecisionView,
    SessionRetryView,
    SessionStatsView,
)

app_name = 'sessions'

urlpatterns = [
    path('', SessionListView.as_view(), name='session-list'),
    path('create/', SessionCreateView.as_view(), name='session-create'),
    path('admin/create/', AdminSessionCreateView.as_view(), name='admin-session-create'),
    path('check-customer/', CustomerSessionCheckView.as_view(), name='customer-session-check'),
    path('search-dlp/', DLPCustomerSearchView.as_view(), name='dlp-customer-search'),
    path('import-dlp/', BulkImportDLPCustomersView.as_view(), name='dlp-bulk-import'),
    path('queue/', SessionQueueView.as_view(), name='session-queue'),
    path('stats/', SessionStatsView.as_view(), name='session-stats'),
    path('<uuid:pk>/', SessionDetailView.as_view(), name='session-detail'),
    path('<uuid:pk>/consent/', SessionConsentView.as_view(), name='session-consent'),
    path('<uuid:pk>/start/', SessionStartView.as_view(), name='session-start'),
    path('<uuid:pk>/end/', SessionEndView.as_view(), name='session-end'),
    path('<uuid:pk>/decision/', SessionDecisionView.as_view(), name='session-decision'),
    path('<uuid:pk>/retry/', SessionRetryView.as_view(), name='session-retry'),
    path('<uuid:pk>/logs/', SessionActionLogView.as_view(), name='session-action-logs'),
    path('<uuid:pk>/log/', SessionActionLogCreateView.as_view(), name='session-action-log-create'),

    # Public OTP-based endpoints (no auth required)
    path('<uuid:pk>/verify-otp/', OTPVerifyView.as_view(), name='session-verify-otp'),
    path('<uuid:pk>/resend-otp/', OTPResendView.as_view(), name='session-resend-otp'),
    path('<uuid:pk>/public/', PublicSessionDetailView.as_view(), name='session-public-detail'),
    path('<uuid:pk>/public/consent/', PublicSessionConsentView.as_view(), name='session-public-consent'),
]

