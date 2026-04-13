"""
Celery Configuration for VideoKYC
"""
import os
from celery import Celery

# Set default settings module - use development for local runs
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

app = Celery('videokyc')

# Load config from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

# Celery Beat Schedule
app.conf.beat_schedule = {
    'cleanup-expired-sessions': {
        'task': 'sessions.tasks.cleanup_expired_sessions',
        'schedule': 300.0,  # Every 5 minutes
    },
    'process-pending-transcripts': {
        'task': 'transcript.tasks.process_transcript',
        'schedule': 60.0,  # Every minute
    },
    'calculate-risk-scores': {
        'task': 'risk.tasks.calculate_pending_risk_scores',
        'schedule': 30.0,  # Every 30 seconds
    },
    'archive-old-recordings': {
        'task': 'recording.tasks.archive_old_recordings',
        'schedule': 86400.0,  # Daily
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

