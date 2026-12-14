"""
Celery configuration for Release Desk.

This module configures Celery for handling:
- Event processing (WhatsApp, M-Pesa, email)
- AI understanding tasks
- Scheduled follow-ups
- Action execution
- Notifications
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'release_desk.settings.development')

app = Celery('release_desk')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure queues
app.conf.task_routes = {
    'apps.events.tasks.*': {'queue': 'events'},
    'apps.ai.tasks.*': {'queue': 'ai'},
    'apps.execution.tasks.*': {'queue': 'execution'},
    'apps.webhooks.tasks.*': {'queue': 'events'},
}

# Configure periodic tasks
app.conf.beat_schedule = {
    'daily-digest': {
        'task': 'apps.actions.tasks.send_daily_digest',
        'schedule': crontab(hour=8, minute=0),  # 8 AM daily
    },
    'check-stale-enquiries': {
        'task': 'apps.cases.tasks.check_stale_enquiries',
        'schedule': crontab(hour='*/4'),  # Every 4 hours
    },
    'payment-reconciliation': {
        'task': 'apps.payments.tasks.reconcile_pending_payments',
        'schedule': crontab(hour='*/2'),  # Every 2 hours
    },
    'audit-checkpoint': {
        'task': 'apps.audit.tasks.create_checkpoint',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task to verify Celery is working."""
    print(f'Request: {self.request!r}')
