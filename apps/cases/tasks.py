"""
Celery tasks for case management.
"""
from celery import shared_task
from django.utils import timezone


@shared_task
def update_case_summary(case_id):
    """
    Update the AI-generated case summary.
    """
    from apps.cases.models import Case
    from apps.ai.models import AITask
    from apps.ai.tasks import run_ai_task
    
    case = Case.objects.get(id=case_id)
    
    # Gather case history
    events = case.events.all().order_by('received_at')
    payments = case.payments.all().order_by('payment_date')
    actions = case.proposed_actions.all().order_by('created_at')
    
    # Build context
    context = {
        'case_number': case.case_number,
        'title': case.title,
        'contact': case.contact.name,
        'events_count': events.count(),
        'payments_count': payments.count(),
        'actions_count': actions.count(),
        'history': []
    }
    
    # Add recent events
    for event in events[:10]:  # Last 10 events
        context['history'].append({
            'type': 'event',
            'source': event.source,
            'received_at': event.received_at.isoformat(),
        })
    
    # Create AI task
    ai_task = AITask.objects.create(
        tenant=case.tenant,
        case=case,
        task_type=AITask.TASK_SUMMARIZE,
        model_used='claude-3-5-haiku-20241022',
        input_data={
            'system': 'You are a business assistant. Summarize the case history concisely.',
            'messages': [{
                'role': 'user',
                'content': f"Summarize this case:\n{context}"
            }]
        }
    )
    
    # Run AI task
    run_ai_task.delay(ai_task.id)
    
    # The summary will be applied in a callback after AI completes
    return ai_task.id


@shared_task
def check_stale_enquiries():
    """
    Check for enquiries that haven't received a response.
    """
    from apps.cases.models import Case
    from django.utils import timezone
    
    # Find open cases with no activity in 24 hours
    cutoff = timezone.now() - timezone.timedelta(hours=24)
    stale_cases = Case.objects.filter(
        status=Case.STATUS_OPEN,
        last_activity_at__lt=cutoff
    )
    
    # Create reminder actions for each
    for case in stale_cases:
        # TODO: Create a reminder proposed action
        pass
    
    return f"Found {stale_cases.count()} stale enquiries"
