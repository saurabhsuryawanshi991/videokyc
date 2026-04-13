"""
Celery Tasks for Sessions
"""
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger('videokyc')


@shared_task
def cleanup_expired_sessions():
    """Mark expired sessions"""
    from .models import Session, SessionStatus
    
    timeout_minutes = 30
    cutoff_time = timezone.now() - timedelta(minutes=timeout_minutes)
    
    expired_count = Session.objects.filter(
        status__in=[SessionStatus.SCHEDULED, SessionStatus.WAITING],
        scheduled_at__lt=cutoff_time
    ).update(status=SessionStatus.EXPIRED)
    
    if expired_count > 0:
        logger.info(f"Marked {expired_count} sessions as expired")
    
    return expired_count


@shared_task
def send_session_reminder(session_id):
    """Send reminder for upcoming session"""
    from .models import Session
    
    try:
        session = Session.objects.get(id=session_id)
        # TODO: Implement email/SMS notification
        logger.info(f"Session reminder sent for {session_id}")
    except Session.DoesNotExist:
        logger.warning(f"Session {session_id} not found for reminder")


@shared_task
def calculate_session_duration_stats():
    """Calculate session duration statistics"""
    from .models import Session, SessionStatus
    from django.db.models import Avg, Count
    
    stats = Session.objects.filter(
        status__in=[SessionStatus.APPROVED, SessionStatus.REJECTED],
        started_at__isnull=False,
        ended_at__isnull=False
    ).aggregate(
        avg_duration=Avg('ended_at') - Avg('started_at'),
        total_completed=Count('id')
    )
    
    logger.info(f"Session stats: {stats}")
    return stats

