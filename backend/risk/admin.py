"""
Risk Admin for VideoKYC
"""
from django.contrib import admin
from .models import RiskAssessment, RiskIndicator, FraudPattern, RiskThreshold


@admin.register(RiskAssessment)
class RiskAssessmentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'session', 'overall_score', 'risk_level',
        'is_flagged', 'requires_manual_review', 'assessment_completed',
        'created_at'
    ]
    list_filter = ['risk_level', 'is_flagged', 'requires_manual_review', 'assessment_completed']
    search_fields = ['session__id', 'session__reference_number']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Session', {
            'fields': ('session',)
        }),
        ('Risk Scores', {
            'fields': (
                'overall_score', 'risk_level',
                'identity_risk_score', 'document_risk_score',
                'behavior_risk_score', 'technical_risk_score',
                'compliance_risk_score'
            )
        }),
        ('Flags', {
            'fields': ('is_flagged', 'requires_manual_review', 'is_blocked')
        }),
        ('Assessment Details', {
            'fields': ('risk_factors', 'mitigating_factors', 'recommendations')
        }),
        ('Review', {
            'fields': ('reviewed_by', 'reviewed_at', 'reviewer_notes', 'assessment_completed')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(RiskIndicator)
class RiskIndicatorAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'assessment', 'category', 'indicator_type',
        'severity', 'score_impact', 'detected_at'
    ]
    list_filter = ['category', 'severity', 'detected_at']
    search_fields = ['assessment__session__id', 'indicator_type']
    readonly_fields = ['id', 'detected_at']


@admin.register(FraudPattern)
class FraudPatternAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'severity', 'base_score', 'is_active', 'created_at'
    ]
    list_filter = ['category', 'severity', 'is_active']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(RiskThreshold)
class RiskThresholdAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'low_threshold', 'medium_threshold', 'high_threshold',
        'auto_block_threshold', 'is_active'
    ]
    list_filter = ['is_active']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at', 'updated_at']

