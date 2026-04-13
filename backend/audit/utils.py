"""
Audit Utilities for VideoKYC - RBI Compliant Logging
"""
import logging
from typing import Optional, Dict, Any
from django.conf import settings

logger = logging.getLogger('videokyc')


def log_audit(
    request=None,
    action: str = None,
    user=None,
    session=None,
    metadata: Optional[Dict[str, Any]] = None,
    was_successful: bool = True,
    error_message: Optional[str] = None
):
    """
    Create an immutable audit log entry.
    
    Args:
        request: Django HTTP request object
        action: AuditAction choice value
        user: User who performed the action
        session: Related VideoKYC session
        metadata: Additional data to log
        was_successful: Whether the action succeeded
        error_message: Error message if action failed
    """
    from .models import AuditLog
    
    try:
        # Extract request context
        ip_address = None
        user_agent = None
        request_method = None
        request_path = None
        latitude = None
        longitude = None
        geo_location_raw = None
        
        if request:
            ip_address = get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:1000]
            request_method = request.method
            request_path = request.get_full_path()[:500]
            
            # Extract geo data from headers (sent by frontend)
            geo_location_raw = request.META.get('HTTP_X_GEO_LOCATION', '')
            if geo_location_raw:
                try:
                    parts = geo_location_raw.split(',')
                    if len(parts) >= 2:
                        latitude = float(parts[0].strip())
                        longitude = float(parts[1].strip())
                except (ValueError, IndexError):
                    pass
        
        # Get user details
        if not user and request:
            user = getattr(request, 'user', None)
            if user and not user.is_authenticated:
                user = None
        
        user_email = user.email if user else None
        user_role = user.role if user and hasattr(user, 'role') else None
        
        # Get session reference
        session_reference = None
        if session:
            session_reference = getattr(session, 'reference_number', str(session.id))
        
        # Get previous log hash for chain integrity
        previous_log = AuditLog.objects.order_by('-created_at').first()
        previous_log_hash = previous_log.log_hash if previous_log else None
        
        # Create audit log - use session_id with .hex to bypass Django model type checking
        # and ensure UUID format matches database storage (without hyphens)
        audit_log = AuditLog(
            action=action,
            user=user,
            user_email=user_email,
            user_role=user_role,
            session_reference=session_reference,
            ip_address=ip_address,
            user_agent=user_agent,
            request_method=request_method,
            request_path=request_path,
            latitude=latitude,
            longitude=longitude,
            geo_location_raw=geo_location_raw,
            metadata=metadata or {},
            was_successful=was_successful,
            error_message=error_message,
            previous_log_hash=previous_log_hash
        )
        if session:
            audit_log.session_id = session.pk.hex
        audit_log.save()
        
        logger.info(f"Audit log created: {action} by {user_email}")
        return audit_log
        
    except Exception as e:
        logger.error(f"Failed to create audit log: {str(e)}")
        # Don't raise exception - audit logging should not break main flow
        return None


def get_client_ip(request) -> str:
    """Extract client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    
    x_real_ip = request.META.get('HTTP_X_REAL_IP')
    if x_real_ip:
        return x_real_ip
    
    return request.META.get('REMOTE_ADDR', '')


def verify_audit_chain(start_date=None, end_date=None) -> Dict[str, Any]:
    """
    Verify the integrity of the audit log chain.
    Returns verification results.
    """
    from .models import AuditLog
    from django.utils import timezone
    
    query = AuditLog.objects.all()
    
    if start_date:
        query = query.filter(created_at__gte=start_date)
    if end_date:
        query = query.filter(created_at__lte=end_date)
    
    logs = query.order_by('created_at')
    
    total_logs = logs.count()
    verified_logs = 0
    broken_chain_at = None
    
    previous_hash = None
    
    for log in logs:
        # Verify hash chain
        if log.previous_log_hash != previous_hash:
            broken_chain_at = str(log.id)
            break
        
        # Verify log hash
        expected_hash = log._generate_hash()
        if log.log_hash != expected_hash:
            broken_chain_at = str(log.id)
            break
        
        previous_hash = log.log_hash
        verified_logs += 1
    
    return {
        'total_logs': total_logs,
        'verified_logs': verified_logs,
        'chain_intact': broken_chain_at is None,
        'broken_chain_at': broken_chain_at,
        'verified_at': timezone.now().isoformat()
    }


def get_session_audit_trail(session_id: str) -> list:
    """
    Get complete audit trail for a session.
    """
    from .models import AuditLog
    
    logs = AuditLog.objects.filter(
        session_id=session_id
    ).order_by('created_at')
    
    return [
        {
            'id': str(log.id),
            'action': log.action,
            'user_email': log.user_email,
            'ip_address': str(log.ip_address) if log.ip_address else None,
            'created_at': log.created_at.isoformat(),
            'metadata': log.metadata,
            'was_successful': log.was_successful
        }
        for log in logs
    ]

