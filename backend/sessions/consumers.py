"""
WebSocket Consumers for VideoKYC - WebRTC Signaling
"""
import json
import pdb
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone

logger = logging.getLogger('videokyc')


class VideoKYCConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for WebRTC signaling in Video KYC sessions.
    Handles offer/answer exchange, ICE candidates, and session events.
    """
    # Group message handlers

    async def session_updated(self, event):
        await self.send(text_data=json.dumps(event["data"]))

    async def SESSION_STEP_UPDATED(self, event):
        await self.send(text_data=json.dumps({
            "type": "SESSION_STEP_UPDATED",
            "session": event["session"]
        }))
    
    async def connect(self):
        """Handle WebSocket connection"""

        self.session_id = self.scope['url_route']['kwargs']['session_id']

        self.room_group_name = f'kyc_{self.session_id}'
        self.user = self.scope.get('user')
        
        if not self.user or self.user.is_anonymous:
            logger.warning(f"Unauthorized WebSocket connection attempt for session {self.session_id}")
            await self.close(code=4001)
            return
        
        # Verify user is part of this session
        is_valid = await self.verify_session_participant()
        if not is_valid:
            logger.warning(f"User {self.user.id} not authorized for session {self.session_id}")
            await self.close(code=4003)
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Notify others in room
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_joined',
                'user_id': str(self.user.id),
                'user_role': self.user.role,
                'user_name': self.user.full_name
            }
        )
        
        logger.info(f"User {self.user.id} connected to session {self.session_id}")

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            # Notify others
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_left',
                    'user_id': str(self.user.id) if self.user else 'unknown',
                }
            )
            
            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
        
        logger.info(f"User disconnected from session {self.session_id}, code: {close_code}")

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            handlers = {
                'offer': self.handle_offer,
                'answer': self.handle_answer,
                'ice_candidate': self.handle_ice_candidate,
                'phrase_display': self.handle_phrase_display,
                'movement_instruction': self.handle_movement_instruction,
                'verification_update': self.handle_verification_update,
                'recording_started': self.handle_recording_started,
                'recording_stopped': self.handle_recording_stopped,
                'movement_verified': self.handle_movement_verified,
                'chat_message': self.handle_chat_message,
                'phrase_confirmed': self.handle_phrase_confirmed,
                'session_event': self.handle_session_event,
                'pan_capture_guide': self.handle_pan_capture_guide,
                'image_quality_update': self.handle_image_quality_update,
                'photo_captured': self.handle_photo_captured,
            }
            
            handler = handlers.get(message_type)
            if handler:
                await handler(data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")

    async def handle_photo_captured(self, data):
        print('handle photo fired well')
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "photo_captured_event",
                "sender": self.channel_name,  # optional but useful
            }
        )

    async def photo_captured_event(self, event):
        print('event of photo captured fired')
        await self.send(text_data=json.dumps({
            "type": "photo_captured",
            'sender_id': str(self.user.id),
        }))

    async def handle_offer(self, data):
        """Handle WebRTC offer"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'webrtc_offer',
                'payload': data.get('payload'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_answer(self, data):
        """Handle WebRTC answer"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'webrtc_answer',
                'payload': data.get('payload'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_ice_candidate(self, data):
        """Handle ICE candidate"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'ice_candidate',
                'payload': data.get('payload'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_phrase_display(self, data):
        """Handle phrase display event"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'phrase_display',
                'phrase': data.get('phrase'),
                'expires_at': data.get('expires_at'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_phrase_confirmed(self, data):
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'phrase_confirmed',
                'verified': data.get('verified', False),
                'sender_id': str(self.user.id),
                'phrase_id': data.get('phrase_id')  # ✅ add this
            }
        )

    async def phrase_confirmed(self, event):
        await self.send(text_data=json.dumps({
            'type': 'phrase_confirmed',
            'verified': event.get('verified'),
            'sender_id': event.get('sender_id'),
            'phrase_id': event.get('phrase_id')  # optional but recommended
        }))

    async def handle_movement_instruction(self, data):
        """Handle movement instruction"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'movement_instruction',
                'instruction': data.get('instruction'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_verification_update(self, data):
        """Handle verification status update"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'verification_update',
                'verification_type': data.get('verification_type'),
                'status': data.get('status'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_recording_started(self, data):
        """Handle recording started event"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'recording_status',
                'status': 'started',
                'timestamp': str(timezone.now()),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_recording_stopped(self, data):
        """Handle recording stopped event"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'recording_status',
                'status': 'stopped',
                'timestamp': str(timezone.now()),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_movement_verified(self, data):
        """Handle movement verified event from customer"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'movement_verified',
                'movement_id': data.get('movement_id'),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_chat_message(self, data):
        """Handle chat message"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': data.get('message'),
                'sender_id': str(self.user.id),
                'sender_name': self.user.full_name,
                'timestamp': str(timezone.now())
            }
        )

    async def handle_session_event(self, data):
        """Handle generic session event"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'session_event',
                'event': data.get('event'),
                'data': data.get('data', {}),
                'sender_id': str(self.user.id),
                'timestamp': str(timezone.now())
            }
        )

    async def handle_pan_capture_guide(self, data):
        """Handle PAN capture guide toggle (officer -> customer)"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'pan_capture_guide',
                'show': data.get('show', False),
                'sender_id': str(self.user.id)
            }
        )

    async def handle_image_quality_update(self, data):
        """Handle image quality update from customer (relay to officer)"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'image_quality_update',
                'brightness': data.get('brightness'),
                'blur_score': data.get('blur_score'),
                'sender_id': str(self.user.id)
            }
        )

    # Group message handlers
    async def pan_capture_guide(self, event):
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'pan_capture_guide',
                'show': event['show'],
                'sender_id': event['sender_id']
            }))

    async def image_quality_update(self, event):
        """Send image quality update to other participants (officer)"""
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'image_quality_update',
                'brightness': event['brightness'],
                'blur_score': event['blur_score'],
                'sender_id': event['sender_id']
            }))

    async def user_joined(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user_joined',
            **event
        }))

    async def user_left(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user_left',
            **event
        }))

    async def webrtc_offer(self, event):
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'offer',
                'payload': event['payload'],
                'sender_id': event['sender_id']
            }))

    async def webrtc_answer(self, event):
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'answer',
                'payload': event['payload'],
                'sender_id': event['sender_id']
            }))

    async def ice_candidate(self, event):
        print(event['sender_id'], self.user.id, 'this is the sender value')
        if event['sender_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'ice_candidate',
                'payload': event['payload'],
                'sender_id': event['sender_id']
            }))

    async def phrase_display(self, event):
        await self.send(text_data=json.dumps({
            'type': 'phrase_display',
            **event
        }))

    async def movement_instruction(self, event):
        await self.send(text_data=json.dumps({
            'type': 'movement_instruction',
            **event
        }))

    async def verification_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'verification_update',
            **event
        }))

    async def recording_status(self, event):
        await self.send(text_data=json.dumps({
            'type': 'recording_status',
            **event
        }))

    async def movement_verified(self, event):
        await self.send(text_data=json.dumps({
            'type': 'movement_verified',
            **event
        }))

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            **event
        }))

    async def session_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'session_event',
            **event
        }))

    @database_sync_to_async
    def verify_session_participant(self):
        """Verify user is participant of the session"""
        from .models import Session
        try:
            session = Session.objects.get(id=self.session_id)
            
            return (
                session.customer_id == self.user.id or
                session.bank_officer_id == self.user.id or
                self.user.is_bank_user()
            )
        except Session.DoesNotExist:
            return False

