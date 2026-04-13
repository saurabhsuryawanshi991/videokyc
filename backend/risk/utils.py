"""
Risk Utility Functions for VideoKYC
"""
import logging
from typing import Dict, Optional
from .engine import RiskEngine
from .models import RiskAssessment

logger = logging.getLogger('videokyc')


def calculate_session_risk(session) -> Optional[RiskAssessment]:
    """
    Calculate and save risk assessment for a session.
    
    Args:
        session: Session instance to assess
        
    Returns:
        RiskAssessment instance or None if assessment fails
    """
    try:
        # Initialize risk engine
        engine = RiskEngine(session)
        
        # Run assessment
        assessment_data = engine.assess()
        
        # Create or update risk assessment
        risk_assessment, created = RiskAssessment.objects.update_or_create(
            session=session,
            defaults={
                'overall_score': assessment_data['overall_score'],
                'risk_level': assessment_data['risk_level'],
                'identity_risk_score': assessment_data['scores']['identity'],
                'document_risk_score': assessment_data['scores']['document'],
                'behavior_risk_score': assessment_data['scores']['behavior'],
                'technical_risk_score': assessment_data['scores'].get('technical', 0),
                'compliance_risk_score': assessment_data['scores'].get('compliance', 0),
                'is_flagged': assessment_data['is_flagged'],
                'requires_manual_review': assessment_data['requires_manual_review'],
                'risk_factors': assessment_data['risk_factors'],
                'mitigating_factors': assessment_data.get('mitigating_factors', []),
                'recommendations': assessment_data['recommendations'],
            }
        )
        
        action = "created" if created else "updated"
        logger.info(
            f"Risk assessment {action} for session {session.reference_number}: "
            f"Score={risk_assessment.overall_score}, Level={risk_assessment.risk_level}"
        )
        
        return risk_assessment
        
    except Exception as e:
        logger.error(f"Error calculating risk for session {session.id}: {str(e)}", exc_info=True)
        return None


def get_risk_level_from_score(score: float) -> str:
    """
    Determine risk level from numerical score.
    
    Args:
        score: Risk score (0-100)
        
    Returns:
        Risk level string: LOW, MEDIUM, HIGH, or CRITICAL
    """
    if score < 25:
        return 'LOW'
    elif score < 50:
        return 'MEDIUM'
    elif score < 75:
        return 'HIGH'
    else:
        return 'CRITICAL'


def should_auto_reject(risk_assessment: RiskAssessment) -> bool:
    """
    Determine if a session should be auto-rejected based on risk assessment.
    
    Args:
        risk_assessment: RiskAssessment instance
        
    Returns:
        True if session should be auto-rejected, False otherwise
    """
    # Auto-reject if critical risk level
    if risk_assessment.risk_level == 'CRITICAL':
        return True
    
    # Auto-reject if overall score is very high
    if risk_assessment.overall_score >= 85:
        return True
    
    # Auto-reject if multiple high-severity risk factors
    high_severity_count = sum(
        1 for factor in risk_assessment.risk_factors
        if factor.get('severity') in ['HIGH', 'CRITICAL']
    )
    if high_severity_count >= 3:
        return True
    
    return False


def should_require_manual_review(risk_assessment: RiskAssessment) -> bool:
    """
    Determine if a session requires manual review.
    
    Args:
        risk_assessment: RiskAssessment instance
        
    Returns:
        True if manual review is required, False otherwise
    """
    # Require review for high or critical risk
    if risk_assessment.risk_level in ['HIGH', 'CRITICAL']:
        return True
    
    # Require review if flagged
    if risk_assessment.is_flagged:
        return True
    
    # Require review if score is above threshold
    if risk_assessment.overall_score >= 60:
        return True
    
    return False

