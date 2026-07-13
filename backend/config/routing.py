"""
WebSocket URL routing for Django Channels
"""
from django.urls import re_path
from sessions.consumers import VideoKYCConsumer

websocket_urlpatterns = [
    re_path(r'kycvideocall/ws/kyc/(?P<session_id>[0-9a-f-]+)/$', VideoKYCConsumer.as_asgi()),
]

