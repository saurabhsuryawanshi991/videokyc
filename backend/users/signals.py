"""
User Signals for VideoKYC
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger('videokyc')

User = get_user_model()


@receiver(post_save, sender=User)
def user_created_handler(sender, instance, created, **kwargs):
    """Handle user creation"""
    if created:
        logger.info(f"New user created: {instance.email} with role {instance.role}")

