"""
Celery tasks for action execution.
"""
from celery import shared_task
from django.utils import timezone
from django.conf import settings


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def execute_action(self, proposed_action_id):
    """
    Execute an approved action.
    """
    from apps.actions.models import ProposedAction
    from apps.execution.models import Execution
    
    try:
        action = ProposedAction.objects.select_related('tenant').get(id=proposed_action_id)
        
        # Check kill switch
        if not settings.AGENTS_ENABLED:
            return "Execution cancelled: kill switch active"
        
        # Verify action is approved and valid
        if not action.is_approved_and_valid():
            return "Action not approved or approval expired"
        
        # Create execution record
        execution = Execution.objects.create(
            tenant=action.tenant,
            proposed_action=action,
            status=Execution.STATUS_QUEUED,
            attempt_number=action.executions.count() + 1
        )
        
        # Update to executing
        execution.status = Execution.STATUS_EXECUTING
        execution.started_at = timezone.now()
        execution.save(update_fields=['status', 'started_at'])
        
        # Route to appropriate executor
        if action.action_type == 'send_whatsapp_message':
            from apps.webhooks.executors import WhatsAppExecutor
            executor = WhatsAppExecutor()
            result = executor.execute(action, execution)
        elif action.action_type == 'send_email':
            from apps.webhooks.executors import EmailExecutor
            executor = EmailExecutor()
            result = executor.execute(action, execution)
        elif action.action_type == 'create_task':
            from apps.cases.executors import TaskExecutor
            executor = TaskExecutor()
            result = executor.execute(action, execution)
        else:
            raise ValueError(f"Unknown action type: {action.action_type}")
        
        # Mark as executed
        execution.status = Execution.STATUS_EXECUTED
        execution.completed_at = timezone.now()
        execution.external_reference = result.get('reference', '')
        execution.result_data = result
        execution.save()
        
        # Log audit
        from apps.audit.tasks import log_audit
        log_audit.delay(
            tenant_id=action.tenant_id,
            action='action_executed',
            actor_user_id=action.approved_by_id,
            related_object_type='proposed_action',
            related_object_id=action.id,
            data={
                'action_type': action.action_type,
                'execution_id': execution.id,
                'external_reference': execution.external_reference
            }
        )
        
    except Exception as exc:
        execution.status = Execution.STATUS_FAILED
        execution.error_message = str(exc)
        execution.completed_at = timezone.now()
        execution.save()
        
        # Retry on transient failures
        if execution.attempt_number < 3:
            raise self.retry(exc=exc, countdown=60 * execution.attempt_number)
        else:
            # Max retries reached, send to manual review
            execution.status = Execution.STATUS_MANUAL_REVIEW
            execution.save()
