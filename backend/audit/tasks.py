"""
Celery Tasks for Audit
"""
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger('videokyc')


@shared_task
def generate_daily_summary():
    """
    Generate daily audit summary.
    Runs at end of each day.
    """
    from .models import AuditLog, AuditSummary, AuditAction
    from django.db.models import Count, Q
    
    yesterday = timezone.now().date() - timedelta(days=1)
    
    # Check if summary already exists
    if AuditSummary.objects.filter(date=yesterday).exists():
        logger.info(f"Summary for {yesterday} already exists")
        return {'success': True, 'message': 'Summary already exists'}
    
    # Get logs for yesterday
    logs = AuditLog.objects.filter(
        created_at__date=yesterday
    )
    
    # Calculate stats
    session_stats = logs.filter(
        action__in=[
            AuditAction.SESSION_CREATED,
            AuditAction.SESSION_APPROVED,
            AuditAction.SESSION_REJECTED
        ]
    ).values('action').annotate(count=Count('id'))
    
    session_counts = {item['action']: item['count'] for item in session_stats}
    
    verification_logs = logs.filter(
        action__in=[
            AuditAction.PHRASE_VERIFIED,
            AuditAction.MOVEMENT_VERIFIED,
            AuditAction.ID_VERIFIED,
            AuditAction.FACE_MATCHED
        ]
    )
    
    login_count = logs.filter(action=AuditAction.USER_LOGIN).count()
    unique_users = logs.exclude(user_email__isnull=True).values(
        'user_email'
    ).distinct().count()
    
    risk_logs = logs.filter(action=AuditAction.RISK_ASSESSED)
    high_risk = risk_logs.filter(metadata__risk_level='HIGH').count()
    
    # Create summary
    summary = AuditSummary.objects.create(
        date=yesterday,
        total_sessions=session_counts.get(AuditAction.SESSION_CREATED, 0),
        approved_sessions=session_counts.get(AuditAction.SESSION_APPROVED, 0),
        rejected_sessions=session_counts.get(AuditAction.SESSION_REJECTED, 0),
        total_verifications=verification_logs.count(),
        successful_verifications=verification_logs.filter(was_successful=True).count(),
        failed_verifications=verification_logs.filter(was_successful=False).count(),
        total_logins=login_count,
        unique_users=unique_users,
        high_risk_sessions=high_risk,
        flagged_sessions=risk_logs.filter(metadata__flagged=True).count()
    )
    
    logger.info(f"Generated audit summary for {yesterday}")
    return {
        'success': True,
        'date': str(yesterday),
        'summary_id': str(summary.id)
    }


@shared_task
def verify_audit_integrity():
    """
    Verify audit log chain integrity.
    Runs daily to ensure no tampering.
    """
    from .utils import verify_audit_chain
    from .models import AuditLog
    
    # Verify last 7 days
    start_date = timezone.now() - timedelta(days=7)
    
    result = verify_audit_chain(start_date=start_date)
    
    if not result['chain_intact']:
        logger.critical(
            f"AUDIT CHAIN INTEGRITY VIOLATION detected at {result['broken_chain_at']}"
        )
        # In production, this would trigger alerts
    else:
        logger.info(f"Audit chain integrity verified: {result['verified_logs']} logs")
    
    return result


@shared_task
def cleanup_old_audit_metadata():
    """
    Clean up old audit log metadata to save space.
    Retains core data for 10 years per RBI.
    Does NOT delete logs, only cleans metadata.
    """
    from .models import AuditLog
    
    # Logs older than 2 years - clean metadata
    threshold = timezone.now() - timedelta(days=730)
    
    updated = AuditLog.objects.filter(
        created_at__lt=threshold,
        metadata__isnull=False
    ).exclude(
        metadata={}
    ).update(
        metadata={'archived': True, 'archived_at': timezone.now().isoformat()}
    )
    
    logger.info(f"Cleaned metadata for {updated} audit logs")
    return {'cleaned_count': updated}


@shared_task
def export_audit_logs(start_date: str, end_date: str, format: str = 'json'):
    """
    Export audit logs for compliance reporting.
    """
    from .models import AuditLog
    from django.core.serializers import serialize
    import json
    from datetime import datetime
    
    start = datetime.fromisoformat(start_date)
    end = datetime.fromisoformat(end_date)
    
    logs = AuditLog.objects.filter(
        created_at__gte=start,
        created_at__lte=end
    ).order_by('created_at')
    
    if format == 'json':
        data = serialize('json', logs)
        filename = f"audit_export_{start.date()}_{end.date()}.json"
    else:
        # CSV format
        import csv
        from io import StringIO
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'id', 'action', 'user_email', 'session_reference',
            'ip_address', 'created_at', 'was_successful'
        ])
        
        for log in logs:
            writer.writerow([
                str(log.id), log.action, log.user_email,
                log.session_reference, str(log.ip_address),
                log.created_at.isoformat(), log.was_successful
            ])
        
        data = output.getvalue()
        filename = f"audit_export_{start.date()}_{end.date()}.csv"
    
    # In production, save to secure storage
    logger.info(f"Exported {logs.count()} audit logs to {filename}")
    
    return {
        'success': True,
        'filename': filename,
        'record_count': logs.count()
    }

