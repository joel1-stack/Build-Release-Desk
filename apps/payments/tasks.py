"""
Celery tasks for payment verification and reconciliation.
"""
from celery import shared_task
from django.utils import timezone


@shared_task
def verify_payment(payment_id):
    """
    Verify a payment using Daraja Transaction Status query.
    """
    from apps.payments.models import Payment
    
    payment = Payment.objects.select_related('tenant').get(id=payment_id)
    
    # Only verify if currently at tier 3 (callback received)
    if payment.evidence_tier != Payment.TIER_3_CALLBACK:
        return "Payment not at correct tier for verification"
    
    # Call Daraja Transaction Status API
    from apps.webhooks.mpesa import MPesaClient
    
    client = MPesaClient(payment.tenant)
    result = client.query_transaction_status(payment.receipt_number)
    
    if result.get('verified'):
        # Upgrade to tier 4
        payment.evidence_tier = Payment.TIER_4_PROVIDER_QUERY
        payment.status = Payment.STATUS_CONFIRMED
        payment.verified_at = timezone.now()
        payment.evidence_data['provider_query'] = result
        payment.save()
        
        # Log audit
        from apps.audit.tasks import log_audit
        log_audit.delay(
            tenant_id=payment.tenant_id,
            action='payment_verified',
            data={
                'payment_id': payment.id,
                'receipt_number': payment.receipt_number,
                'amount': float(payment.amount),
                'tier': payment.evidence_tier
            }
        )
    
    return result


@shared_task
def reconcile_pending_payments():
    """
    Reconcile pending payments against provider status.
    """
    from apps.payments.models import Payment
    
    # Find payments pending verification for more than 1 hour
    cutoff = timezone.now() - timezone.timedelta(hours=1)
    pending_payments = Payment.objects.filter(
        status=Payment.STATUS_PENDING_VERIFICATION,
        created_at__lt=cutoff
    )
    
    verified_count = 0
    
    for payment in pending_payments:
        try:
            verify_payment.delay(payment.id)
            verified_count += 1
        except Exception:
            continue
    
    return f"Queued {verified_count} payments for verification"
