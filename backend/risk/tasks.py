"""
Celery Tasks for Risk Assessment
"""
from celery import shared_task
from django.utils import timezone
import logging

logger = logging.getLogger('videokyc')


@shared_task
def assess_session_risk(session_id: str):
    """
    Async risk assessment for a session.
    """
    from .models import RiskAssessment, RiskIndicator
    from .engine import RiskEngine
    from sessions.models import Session
    
    try:
        session = Session.objects.get(id=session_id)
        
        # Run assessment
        engine = RiskEngine(session)
        result = engine.assess()
        
        # Create or update assessment
        assessment, created = RiskAssessment.objects.update_or_create(
            session=session,
            defaults={
                'overall_score': result['overall_score'],
                'risk_level': result['risk_level'],
                'identity_risk_score': result['category_scores']['identity'],
                'document_risk_score': result['category_scores']['document'],
                'behavior_risk_score': result['category_scores']['behavior'],
                'technical_risk_score': result['category_scores']['technical'],
                'compliance_risk_score': result['category_scores']['compliance'],
                'risk_factors': result['risk_factors'],
                'mitigating_factors': result['mitigating_factors'],
                'recommendations': result['recommendations'],
                'is_flagged': result['is_flagged'],
                'requires_manual_review': result['requires_manual_review'],
                'assessment_completed': True
            }
        )
        
        # Create risk indicators
        if created:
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
        
        logger.info(f"Risk assessment completed for session {session_id}: {result['risk_level']}")
        return {
            'success': True,
            'session_id': session_id,
            'risk_level': result['risk_level'],
            'overall_score': result['overall_score']
        }
        
    except Session.DoesNotExist:
        logger.error(f"Session {session_id} not found")
        return {'success': False, 'error': 'Session not found'}
    except Exception as e:
        logger.error(f"Risk assessment failed: {str(e)}")
        return {'success': False, 'error': str(e)}


@shared_task
def batch_risk_assessment():
    """
    Batch risk assessment for sessions without assessment.
    """
    from .models import RiskAssessment
    from sessions.models import Session
    
    # Find sessions without risk assessment
    assessed_sessions = RiskAssessment.objects.values_list('session_id', flat=True)
    
    unassessed = Session.objects.filter(
        status__in=['COMPLETED', 'APPROVED', 'REJECTED']
    ).exclude(
        id__in=assessed_sessions
    )[:50]  # Process 50 at a time
    
    assessed_count = 0
    for session in unassessed:
        assess_session_risk.delay(str(session.id))
        assessed_count += 1
    
    logger.info(f"Queued {assessed_count} sessions for risk assessment")
    return {'queued_count': assessed_count}


@shared_task
def flag_high_risk_sessions():
    """
    Flag sessions with high risk scores for review.
    """
    from .models import RiskAssessment
    from sessions.models import Session
    
    # Find high risk unflagged sessions
    high_risk = RiskAssessment.objects.filter(
        risk_level__in=['HIGH', 'CRITICAL'],
        is_flagged=False
    )
    
    flagged_count = 0
    for assessment in high_risk:
        assessment.is_flagged = True
        assessment.save()
        flagged_count += 1
    
    logger.info(f"Flagged {flagged_count} high-risk sessions")
    return {'flagged_count': flagged_count}


@shared_task
def generate_risk_report():
    """
    Generate daily risk report.
    """
    from .models import RiskAssessment, RiskLevel
    from django.db.models import Count, Avg
    from datetime import timedelta
    
    yesterday = timezone.now().date() - timedelta(days=1)
    
    assessments = RiskAssessment.objects.filter(
        created_at__date=yesterday
    )
    
    # Calculate statistics
    total = assessments.count()
    
    level_counts = assessments.values('risk_level').annotate(
        count=Count('id')
    )
    
    avg_score = assessments.aggregate(avg=Avg('overall_score'))['avg'] or 0
    
    flagged_count = assessments.filter(is_flagged=True).count()
    
    report = {
        'date': str(yesterday),
        'total_assessments': total,
        'average_risk_score': round(avg_score, 2),
        'flagged_sessions': flagged_count,
        'risk_distribution': {
            item['risk_level']: item['count'] 
            for item in level_counts
        }
    }
    
    logger.info(f"Risk report generated for {yesterday}: {report}")
    return report


@shared_task
def detect_fraud_patterns(session_id: str):
    """
    Detect known fraud patterns in a session.
    """
    from .models import FraudPattern, RiskAssessment, RiskIndicator
    from sessions.models import Session
    
    try:
        session = Session.objects.get(id=session_id)
        assessment = RiskAssessment.objects.filter(session=session).first()
        
        if not assessment:
            return {'success': False, 'error': 'No assessment found'}
        
        active_patterns = FraudPattern.objects.filter(is_active=True)
        detected_patterns = []
        
        for pattern in active_patterns:
            # Simple rule matching (in production, would be more sophisticated)
            rules = pattern.detection_rules
            
            matched = True
            for rule_key, rule_value in rules.items():
                session_value = getattr(session, rule_key, None)
                if session_value != rule_value:
                    matched = False
                    break
            
            if matched:
                detected_patterns.append(pattern.name)
                
                RiskIndicator.objects.create(
                    assessment=assessment,
                    category='FRAUD',
                    indicator_type=f'pattern_{pattern.name}',
                    description=pattern.description,
                    severity=pattern.severity,
                    score_impact=pattern.base_score,
                    detection_source='fraud_pattern_detection'
                )
        
        if detected_patterns:
            logger.warning(f"Fraud patterns detected for session {session_id}: {detected_patterns}")
        
        return {
            'success': True,
            'session_id': session_id,
            'detected_patterns': detected_patterns
        }
        
    except Session.DoesNotExist:
        return {'success': False, 'error': 'Session not found'}

