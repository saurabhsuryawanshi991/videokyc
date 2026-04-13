"""
Risk Views for VideoKYC
"""
from rest_framework import views, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import RiskAssessment, RiskIndicator, FraudPattern, RiskThreshold
from .serializers import (
    RiskAssessmentSerializer, RiskAssessmentListSerializer,
    RiskIndicatorSerializer, FraudPatternSerializer,
    RiskThresholdSerializer, RiskAssessmentRequestSerializer,
    RiskReviewSerializer
)
from .engine import RiskEngine
from sessions.models import Session
from users.permissions import IsBankUser, IsAdmin, IsBankSupervisor
from audit.utils import log_audit


class RiskAssessmentView(views.APIView):
    """Trigger or get risk assessment for a session"""
    permission_classes = [IsAuthenticated, IsBankUser]

    def post(self, request):
        serializer = RiskAssessmentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session = get_object_or_404(
            Session,
            id=serializer.validated_data['session_id']
        )
        
        force_reassess = serializer.validated_data.get('force_reassess', False)
        
        # Check for existing assessment
        existing = RiskAssessment.objects.filter(session=session).first()
        if existing and not force_reassess:
            return Response({
                'success': True,
                'message': 'Assessment already exists',
                'assessment': RiskAssessmentSerializer(existing).data
            })
        
        # Run risk assessment
        engine = RiskEngine(session)
        result = engine.assess()
        
        # Create or update assessment
        if existing:
            assessment = existing
        else:
            assessment = RiskAssessment(session=session)
        
        assessment.overall_score = result['overall_score']
        assessment.risk_level = result['risk_level']
        assessment.identity_risk_score = result['category_scores']['identity']
        assessment.document_risk_score = result['category_scores']['document']
        assessment.behavior_risk_score = result['category_scores']['behavior']
        assessment.technical_risk_score = result['category_scores']['technical']
        assessment.compliance_risk_score = result['category_scores']['compliance']
        assessment.risk_factors = result['risk_factors']
        assessment.mitigating_factors = result['mitigating_factors']
        assessment.recommendations = result['recommendations']
        assessment.is_flagged = result['is_flagged']
        assessment.requires_manual_review = result['requires_manual_review']
        assessment.assessment_completed = True
        assessment.save()
        
        # Create risk indicators
        for factor in result['risk_factors']:
            RiskIndicator.objects.create(
                assessment=assessment,
                category=factor['category'],
                indicator_type=factor['type'],
                description=factor['description'],
                severity=factor['severity'],
                score_impact=factor['impact'],
                confidence=0.9
            )
        
        log_audit(
            request=request,
            action='RISK_ASSESSED',
            user=request.user,
            session=session,
            metadata={
                'assessment_id': str(assessment.id),
                'risk_level': result['risk_level'],
                'overall_score': result['overall_score'],
                'flagged': result['is_flagged']
            }
        )
        
        return Response({
            'success': True,
            'message': 'Risk assessment completed',
            'assessment': RiskAssessmentSerializer(assessment).data
        })


class RiskAssessmentDetailView(generics.RetrieveAPIView):
    """Get risk assessment details"""
    serializer_class = RiskAssessmentSerializer
    permission_classes = [IsAuthenticated, IsBankUser]
    queryset = RiskAssessment.objects.all()
    lookup_field = 'id'


class RiskAssessmentListView(generics.ListAPIView):
    """List risk assessments with filtering"""
    serializer_class = RiskAssessmentListSerializer
    permission_classes = [IsAuthenticated, IsBankUser]

    def get_queryset(self):
        queryset = RiskAssessment.objects.all()
        
        risk_level = self.request.query_params.get('risk_level')
        if risk_level:
            queryset = queryset.filter(risk_level=risk_level)
        
        flagged = self.request.query_params.get('flagged')
        if flagged:
            queryset = queryset.filter(is_flagged=flagged.lower() == 'true')
        
        manual_review = self.request.query_params.get('manual_review')
        if manual_review:
            queryset = queryset.filter(requires_manual_review=manual_review.lower() == 'true')
        
        return queryset.select_related('session')[:100]


class RiskManualReviewView(views.APIView):
    """Submit manual risk review"""
    permission_classes = [IsAuthenticated, IsBankSupervisor]

    def post(self, request):
        serializer = RiskReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        assessment = get_object_or_404(
            RiskAssessment,
            id=serializer.validated_data['assessment_id']
        )
        
        assessment.reviewed_by = request.user
        assessment.reviewed_at = timezone.now()
        assessment.reviewer_notes = serializer.validated_data['reviewer_notes']
        
        if 'override_risk_level' in serializer.validated_data:
            assessment.risk_level = serializer.validated_data['override_risk_level']
        
        assessment.requires_manual_review = False
        assessment.save()
        
        log_audit(
            request=request,
            action='RISK_ASSESSED',
            user=request.user,
            session=assessment.session,
            metadata={
                'assessment_id': str(assessment.id),
                'action': 'manual_review',
                'approved': serializer.validated_data['is_approved']
            }
        )
        
        return Response({
            'success': True,
            'message': 'Manual review submitted',
            'assessment': RiskAssessmentSerializer(assessment).data
        })


class FraudPatternListView(generics.ListCreateAPIView):
    """List and create fraud patterns"""
    serializer_class = FraudPatternSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = FraudPattern.objects.filter(is_active=True)


class RiskThresholdListView(generics.ListAPIView):
    """List risk thresholds"""
    serializer_class = RiskThresholdSerializer
    permission_classes = [IsAuthenticated, IsBankUser]
    queryset = RiskThreshold.objects.filter(is_active=True)

