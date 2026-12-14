"""
Celery tasks for proposed actions and approvals.
"""
from celery import shared_task
from django.utils import timezone


@shared_task
def send_daily_digest():
    """
    Send daily digest of pending approvals to each user.
    """
    from apps.actions.models import ProposedAction
    from apps.tenants.models import TenantMembership
    from django.core.mail import send_mail
    from django.conf import settings
    
    digests_sent = 0
    
    # For each active tenant
    for membership in TenantMembership.objects.filter(
        is_active=True,
        tenant__is_active=True
    ).select_related('user', 'tenant'):
        
        user = membership.user
        tenant = membership.tenant
        
        # Count pending items
        pending_approvals = ProposedAction.objects.filter(
            tenant=tenant,
            status=ProposedAction.STATUS_PENDING_APPROVAL
        ).count()
        
        if pending_approvals == 0:
            continue
        
        # Send digest email
        subject = f"Release Desk Daily Digest - {pending_approvals} pending approvals"
        message = f"""
Hello {user.get_short_name()},

You have {pending_approvals} actions awaiting approval in {tenant.name}.

Review and approve at: https://yourdomain.com/approvals/

Best regards,
Release Desk
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
            digests_sent += 1
        except Exception:
            continue
    
    return f"Sent {digests_sent} daily digests"


@shared_task
def expire_stale_approvals():
    """
    Mark expired approvals as expired.
    """
    from apps.actions.models import ProposedAction
    
    now = timezone.now()
    
    expired_count = ProposedAction.objects.filter(
        status__in=[ProposedAction.STATUS_APPROVED, ProposedAction.STATUS_AUTO_APPROVED],
        approval_expires_at__lt=now
    ).update(status=ProposedAction.STATUS_EXPIRED)
    
    return f"Expired {expired_count} stale approvals"
