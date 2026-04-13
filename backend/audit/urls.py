"""
Audit URLs for VideoKYC
"""
from django.urls import path
from .views import (
    AuditLogListView, AuditLogDetailView, SessionAuditTrailView,
    AuditChainVerifyView, AuditSummaryListView, AuditSummaryDetailView,
    AuditStatsView
)

app_name = 'audit'

urlpatterns = [
    path('logs/', AuditLogListView.as_view(), name='audit-logs'),
    path('logs/<uuid:id>/', AuditLogDetailView.as_view(), name='audit-log-detail'),
    path('session/<uuid:session_id>/trail/', SessionAuditTrailView.as_view(), name='session-trail'),
    path('chain/verify/', AuditChainVerifyView.as_view(), name='chain-verify'),
    path('summaries/', AuditSummaryListView.as_view(), name='summaries'),
    path('summary/<str:date>/', AuditSummaryDetailView.as_view(), name='summary-detail'),
    path('stats/', AuditStatsView.as_view(), name='stats'),
]

