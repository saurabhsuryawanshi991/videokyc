"""
Risk URLs for VideoKYC
"""
from django.urls import path
from .views import (
    RiskAssessmentView, RiskAssessmentDetailView, RiskAssessmentListView,
    RiskManualReviewView, FraudPatternListView, RiskThresholdListView
)

app_name = 'risk'

urlpatterns = [
    path('assess/', RiskAssessmentView.as_view(), name='assess'),
    path('assessment/<uuid:id>/', RiskAssessmentDetailView.as_view(), name='assessment-detail'),
    path('assessments/', RiskAssessmentListView.as_view(), name='assessments'),
    path('review/', RiskManualReviewView.as_view(), name='manual-review'),
    path('patterns/', FraudPatternListView.as_view(), name='fraud-patterns'),
    path('thresholds/', RiskThresholdListView.as_view(), name='thresholds'),
]

