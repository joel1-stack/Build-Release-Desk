"""
Celery tasks for event processing.
"""
from celery import shared_task
from django.utils import timezone
from .models import Event


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_event(self, event_id):
    """
    Process an incoming event.
    Routes to appropriate handler based on event source.
    """
    try:
        event = Event.objects.get(id=event_id)
        
        # Update status
        event.status = Event.STATUS_PROCESSING
        event.save(update_fields=['status', 'updated_at'])
        
        # Route to appropriate processor
        if event.source == Event.SOURCE_WHATSAPP:
            from apps.webhooks.processors import WhatsAppProcessor
            processor = WhatsAppProcessor()
            processor.process(event)
        elif event.source == Event.SOURCE_MPESA:
            from apps.webhooks.processors import MPesaProcessor
            processor = MPesaProcessor()
            processor.process(event)
        elif event.source == Event.SOURCE_EMAIL:
            from apps.webhooks.processors import EmailProcessor
            processor = EmailProcessor()
            processor.process(event)
        
        # Mark as processed
        event.status = Event.STATUS_PROCESSED
        event.processed_at = timezone.now()
        event.save(update_fields=['status', 'processed_at', 'updated_at'])
        
    except Event.DoesNotExist:
        # Event was deleted, don't retry
        return
    except Exception as exc:
        # Increment retry count
        event.retry_count += 1
        event.error_message = str(exc)
        event.status = Event.STATUS_FAILED
        event.save(update_fields=['retry_count', 'error_message', 'status', 'updated_at'])
        
        # Retry if under limit
        if event.retry_count < 3:
            raise self.retry(exc=exc)
        else:
            # Max retries reached, log and alert
            from apps.audit.tasks import log_audit
            log_audit.delay(
                tenant_id=event.tenant_id,
                action='event_processing_failed',
                data={
                    'event_id': event.id,
                    'error': str(exc),
                    'retry_count': event.retry_count
                }
            )
