"""
Custom Exception Handlers for VideoKYC
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger('videokyc')


def custom_exception_handler(exc, context):
    """
    Custom exception handler that adds error codes and logs exceptions.
    """
    response = exception_handler(exc, context)
    
    if response is not None:
        # Log the exception
        logger.error(
            f"API Exception: {exc.__class__.__name__} - {str(exc)}",
            extra={
                'view': context.get('view').__class__.__name__ if context.get('view') else None,
                'request_path': context.get('request').path if context.get('request') else None,
                'status_code': response.status_code,
            }
        )
        
        # Add error code to response
        error_code = getattr(exc, 'error_code', f'ERR_{response.status_code}')
        
        response.data = {
            'success': False,
            'error_code': error_code,
            'message': response.data.get('detail', str(exc)) if isinstance(response.data, dict) else str(response.data),
            'errors': response.data if isinstance(response.data, dict) else None,
        }
    
    return response


class VideoKYCException(Exception):
    """Base exception for VideoKYC"""
    error_code = 'VIDEOKYC_ERROR'
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'An error occurred'

    def __init__(self, message=None, error_code=None):
        self.message = message or self.default_message
        if error_code:
            self.error_code = error_code
        super().__init__(self.message)


class SessionExpiredException(VideoKYCException):
    error_code = 'SESSION_EXPIRED'
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'KYC session has expired'


class VerificationFailedException(VideoKYCException):
    error_code = 'VERIFICATION_FAILED'
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Verification failed'


class MaxAttemptsExceededException(VideoKYCException):
    error_code = 'MAX_ATTEMPTS_EXCEEDED'
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_message = 'Maximum verification attempts exceeded'


class InvalidDocumentException(VideoKYCException):
    error_code = 'INVALID_DOCUMENT'
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Invalid identity document'


class FaceMismatchException(VideoKYCException):
    error_code = 'FACE_MISMATCH'
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Face does not match identity document'

