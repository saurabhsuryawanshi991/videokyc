"""
Risk Models for VideoKYC - Fraud Detection and Risk Scoring
"""
import uuid
from django.db import models
from django.conf import settings


class RiskLevel(models.TextChoices):
    """Risk level classifications"""
    LOW = 'LOW', 'Low Risk'
    MEDIUM = 'MEDIUM', 'Medium Risk'
    HIGH = 'HIGH', 'High Risk'
    CRITICAL = 'CRITICAL', 'Critical Risk'


class RiskCategory(models.TextChoices):
    """Risk category types"""
    IDENTITY = 'IDENTITY', 'Identity Risk'
    DOCUMENT = 'DOCUMENT', 'Document Risk'
    BEHAVIOR = 'BEHAVIOR', 'Behavioral Risk'
    TECHNICAL = 'TECHNICAL', 'Technical Risk'
    COMPLIANCE = 'COMPLIANCE', 'Compliance Risk'
    FRAUD = 'FRAUD', 'Fraud Risk'


class RiskAssessment(models.Model):
    """
    Risk Assessment for VideoKYC Session.
    Stores comprehensive risk analysis and scoring.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.OneToOneField(
        'sessions.Session',
        on_delete=models.PROTECT,
        related_name='risk_assessment'
    )
    
    # Overall risk score (0-100)
    overall_score = models.FloatField(default=0.0)
    risk_level = models.CharField(
        max_length=20,
        choices=RiskLevel.choices,
        default=RiskLevel.LOW
    )
    
    # Category scores
    identity_risk_score = models.FloatField(default=0.0)
    document_risk_score = models.FloatField(default=0.0)
    behavior_risk_score = models.FloatField(default=0.0)
    technical_risk_score = models.FloatField(default=0.0)
    compliance_risk_score = models.FloatField(default=0.0)
    
    # Flags
    is_flagged = models.BooleanField(default=False)
    requires_manual_review = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)
    
    # Assessment details
    risk_factors = models.JSONField(default=list, blank=True)
    mitigating_factors = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    
    # Reviewer details
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='risk_reviews'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewer_notes = models.TextField(null=True, blank=True)
    
    # Status
    assessment_completed = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'risk_assessments'
        ordering = ['-created_at']

    def __str__(self):
        return f"Risk Assessment for Session {self.session_id} - {self.risk_level}"

    def calculate_overall_score(self):
        """Calculate weighted overall risk score"""
        weights = {
            'identity': 0.30,
            'document': 0.25,
            'behavior': 0.20,
            'technical': 0.10,
            'compliance': 0.15
        }
        
        self.overall_score = (
            self.identity_risk_score * weights['identity'] +
            self.document_risk_score * weights['document'] +
            self.behavior_risk_score * weights['behavior'] +
            self.technical_risk_score * weights['technical'] +
            self.compliance_risk_score * weights['compliance']
        )
        
        # Determine risk level
        if self.overall_score >= 80:
            self.risk_level = RiskLevel.CRITICAL
        elif self.overall_score >= 60:
            self.risk_level = RiskLevel.HIGH
        elif self.overall_score >= 40:
            self.risk_level = RiskLevel.MEDIUM
        else:
            self.risk_level = RiskLevel.LOW
        
        # Set flags based on risk level
        self.is_flagged = self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        self.requires_manual_review = self.risk_level == RiskLevel.CRITICAL
        
        return self.overall_score


class RiskIndicator(models.Model):
    """
    Individual risk indicator detected during assessment.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(
        RiskAssessment,
        on_delete=models.CASCADE,
        related_name='indicators'
    )
    
    # Indicator details
    category = models.CharField(max_length=20, choices=RiskCategory.choices)
    indicator_type = models.CharField(max_length=100)
    description = models.TextField()
    
    # Scoring
    severity = models.CharField(max_length=20, choices=RiskLevel.choices)
    score_impact = models.FloatField(default=0.0)
    
    # Evidence
    evidence = models.JSONField(default=dict, blank=True)
    confidence = models.FloatField(default=0.0)
    
    # Detection details
    detected_at = models.DateTimeField(auto_now_add=True)
    detection_source = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'risk_indicators'
        ordering = ['-detected_at']

    def __str__(self):
        return f"{self.indicator_type} - {self.severity}"


class FraudPattern(models.Model):
    """
    Known fraud patterns for detection.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=RiskCategory.choices)
    
    # Detection rules (JSON format)
    detection_rules = models.JSONField(default=dict)
    
    # Scoring
    severity = models.CharField(max_length=20, choices=RiskLevel.choices)
    base_score = models.FloatField(default=50.0)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        db_table = 'fraud_patterns'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.severity}"


class RiskThreshold(models.Model):
    """
    Configurable risk thresholds.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)
    
    # Threshold values
    low_threshold = models.FloatField(default=40.0)
    medium_threshold = models.FloatField(default=60.0)
    high_threshold = models.FloatField(default=80.0)
    
    # Actions
    auto_block_threshold = models.FloatField(default=90.0)
    manual_review_threshold = models.FloatField(default=70.0)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'risk_thresholds'

    def __str__(self):
        return self.name

