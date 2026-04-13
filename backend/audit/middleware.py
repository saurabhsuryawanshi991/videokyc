"""
Audit Middleware for VideoKYC
Logs API requests for RBI compliance
"""
import logging
import time
from django.utils import timezone

logger = logging.getLogger('videokyc')


class AuditMiddleware:
    """
    Middleware to log API requests for audit purposes.
    Only logs significant API actions, not all requests.
    """
    
    # Paths to audit
    AUDIT_PATHS = [
        '/api/sessions/',
        '/api/verification/',
        '/api/recording/',
        '/api/auth/token/',
    ]
    
    # Methods to audit
    AUDIT_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if this request should be audited
        should_audit = self._should_audit(request)
        
        if should_audit:
            start_time = time.time()
        
        # Process request
        response = self.get_response(request)
        
        if should_audit:
            self._log_request(request, response, time.time() - start_time)
        
        return response
    
    def _should_audit(self, request):
        """Determine if request should be audited"""
        # Check method
        if request.method not in self.AUDIT_METHODS:
            return False
        
        # Check path
        path = request.path
        for audit_path in self.AUDIT_PATHS:
            if path.startswith(audit_path):
                return True
        
        return False
    
    def _log_request(self, request, response, duration):
        """Log the request for audit"""
        try:
            from .utils import get_client_ip
            
            user = getattr(request, 'user', None)
            user_info = f"user={user.email}" if user and user.is_authenticated else "anonymous"
            
            logger.info(
                f"AUDIT: {request.method} {request.path} "
                f"status={response.status_code} "
                f"duration={duration:.3f}s "
                f"{user_info} "
                f"ip={get_client_ip(request)}"
            )
        except Exception as e:
            logger.error(f"Audit logging failed: {str(e)}")

