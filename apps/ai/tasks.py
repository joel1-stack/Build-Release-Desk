"""
Celery tasks for AI processing.
"""
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from decimal import Decimal
import anthropic


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def run_ai_task(self, task_id):
    """
    Execute an AI task (classification, summarization, drafting).
    """
    from apps.ai.models import AITask, AISpendTracker
    
    try:
        task = AITask.objects.select_related('tenant').get(id=task_id)
        
        # Check kill switch
        if not settings.AGENTS_ENABLED:
            task.status = AITask.STATUS_FAILED
            task.error_message = "Agent execution disabled (kill switch active)"
            task.save()
            return
        
        # Check daily spend cap
        today = timezone.now().date()
        tracker, _ = AISpendTracker.objects.get_or_create(
            tenant=task.tenant,
            date=today
        )
        
        if tracker.cap_reached:
            task.status = AITask.STATUS_FAILED
            task.error_message = "Daily AI spend cap reached"
            task.save()
            return
        
        # Update status
        task.status = AITask.STATUS_PROCESSING
        task.save(update_fields=['status'])
        
        start_time = timezone.now()
        
        # Call Anthropic API
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        
        # Build messages
        messages = task.input_data.get('messages', [])
        system_prompt = task.input_data.get('system', '')
        
        response = client.messages.create(
            model=task.model_used,
            max_tokens=settings.ANTHROPIC_MAX_TOKENS,
            system=system_prompt if system_prompt else None,
            messages=messages
        )
        
        # Calculate duration
        end_time = timezone.now()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        
        # Extract usage
        task.input_tokens = response.usage.input_tokens
        task.output_tokens = response.usage.output_tokens
        task.total_tokens = task.input_tokens + task.output_tokens
        
        # Estimate cost (approximate rates)
        # Claude Sonnet: $3/MTok input, $15/MTok output
        # Claude Haiku: $1/MTok input, $5/MTok output
        if 'sonnet' in task.model_used.lower():
            input_rate = Decimal('0.000003')
            output_rate = Decimal('0.000015')
        else:  # Haiku
            input_rate = Decimal('0.000001')
            output_rate = Decimal('0.000005')
        
        task.estimated_cost_usd = (
            (Decimal(task.input_tokens) * input_rate) +
            (Decimal(task.output_tokens) * output_rate)
        )
        
        # Store output
        task.output_data = {
            'content': response.content[0].text if response.content else '',
            'stop_reason': response.stop_reason,
            'model': response.model,
        }
        
        task.status = AITask.STATUS_COMPLETED
        task.completed_at = end_time
        task.duration_ms = duration_ms
        task.save()
        
        # Update spend tracker
        tracker.total_tasks += 1
        tracker.total_tokens += task.total_tokens
        tracker.total_cost_usd += task.estimated_cost_usd
        
        # Check if cap reached
        if tracker.total_cost_usd >= task.tenant.daily_ai_spend_cap:
            tracker.cap_reached = True
            tracker.cap_reached_at = timezone.now()
        
        tracker.save()
        
    except Exception as exc:
        task.status = AITask.STATUS_FAILED
        task.error_message = str(exc)
        task.save()
        
        # Retry on transient errors
        if 'rate_limit' in str(exc).lower() or 'timeout' in str(exc).lower():
            raise self.retry(exc=exc)


@shared_task
def cleanup_old_ai_tasks():
    """Remove AI tasks older than 90 days."""
    from apps.ai.models import AITask
    cutoff_date = timezone.now() - timezone.timedelta(days=90)
    deleted_count, _ = AITask.objects.filter(created_at__lt=cutoff_date).delete()
    return f"Deleted {deleted_count} old AI tasks"
