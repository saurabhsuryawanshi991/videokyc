from django.apps import AppConfig


class SessionsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sessions'
    label = 'kyc_sessions'  # Unique label to avoid conflict with django.contrib.sessions
    verbose_name = 'Video KYC Sessions'

