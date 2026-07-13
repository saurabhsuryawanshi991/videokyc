"""
Custom Middleware for VideoKYC
"""
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from urllib.parse import parse_qs
import logging

logger = logging.getLogger('videokyc')


class JWTAuthMiddleware:
    """
    JWT Authentication middleware for Django Channels WebSocket connections.
    Extracts token from query string and authenticates user.
    """
    
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Get token from query string
        query_string = scope.get('query_string', b'').decode()
        query_params = parse_qs(query_string)
        print(query_params, 'the queey params value it is')
        token = query_params.get('token', [None])[0]
        
        if token:
            scope['user'] = await self.get_user_from_token(token)
        else:
            scope['user'] = AnonymousUser()
        
        return await self.app(scope, receive, send)

    @database_sync_to_async
    def get_user_from_token(self, token):
        """Validate JWT token or OTP access token and return user"""
        from django.contrib.auth import get_user_model
        from sessions.models import SessionOTP
        User = get_user_model()

        # First, try JWT token
        try:
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            user = User.objects.get(id=user_id)
            return user
        except (InvalidToken, TokenError, User.DoesNotExist):
            pass  # Try OTP access token next

        # Second, try OTP access token
        try:
            # verify_access_token returns a Session object, not SessionOTP
            session = SessionOTP.verify_access_token(token)
            if session and session.customer:
                logger.info(f"WebSocket authenticated via OTP access token for session {session.id}")
                return session.customer
        except Exception as e:
            logger.warning(f"OTP access token validation failed: {str(e)}")

        logger.warning(f"WebSocket auth failed for token")
        return AnonymousUser()

