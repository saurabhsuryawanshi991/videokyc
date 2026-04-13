"""
Risk Serializers for VideoKYC
"""
from rest_framework import serializers
from .models import RiskAssessment, RiskIndicator, FraudPattern, RiskThreshold


class RiskIndicatorSerializer(serializers.ModelSerializer):
    """Serializer for risk indicators"""
    
    class Meta:
        model = RiskIndicator
        fields = [
            'id', 'category', 'indicator_type', 'description',
            'severity', 'score_impact', 'evidence', 'confidence',
            'detected_at', 'detection_source'
        ]
        read_only_fields = ['id', 'detected_at']


class RiskAssessmentSerializer(serializers.ModelSerializer):
    """Serializer for risk assessments"""
    indicators = RiskIndicatorSerializer(many=True, read_only=True)
    reviewed_by_email = serializers.CharField(
        source='reviewed_by.email', 
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = RiskAssessment
        fields = [
            'id', 'session', 'overall_score', 'risk_level',
            'identity_risk_score', 'document_risk_score',
            'behavior_risk_score', 'technical_risk_score',
            'compliance_risk_score', 'is_flagged', 'requires_manual_review',
            'is_blocked', 'risk_factors', 'mitigating_factors',
            'recommendations', 'reviewed_by', 'reviewed_by_email',
            'reviewed_at', 'reviewer_notes', 'assessment_completed',
            'created_at', 'updated_at', 'indicators'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class RiskAssessmentListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for risk assessment listings"""
    
    class Meta:
        model = RiskAssessment
        fields = [
            'id', 'session', 'overall_score', 'risk_level',
            'is_flagged', 'requires_manual_review', 'assessment_completed',
            'created_at'
        ]
        read_only_fields = fields


class FraudPatternSerializer(serializers.ModelSerializer):
    """Serializer for fraud patterns"""
    
    class Meta:
        model = FraudPattern
        fields = [
            'id', 'name', 'description', 'category',
            'detection_rules', 'severity', 'base_score',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class RiskThresholdSerializer(serializers.ModelSerializer):
    """Serializer for risk thresholds"""
    
    class Meta:
        model = RiskThreshold
        fields = [
            'id', 'name', 'description', 'low_threshold',
            'medium_threshold', 'high_threshold', 'auto_block_threshold',
            'manual_review_threshold', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class RiskAssessmentRequestSerializer(serializers.Serializer):
    """Serializer for risk assessment request"""
    session_id = serializers.UUIDField()
    force_reassess = serializers.BooleanField(default=False)


class RiskReviewSerializer(serializers.Serializer):
    """Serializer for manual risk review"""
    assessment_id = serializers.UUIDField()
    reviewer_notes = serializers.CharField(max_length=2000)
    override_risk_level = serializers.ChoiceField(
        choices=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'],
        required=False
    )
    is_approved = serializers.BooleanField()

