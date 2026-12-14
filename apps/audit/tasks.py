"""
Celery tasks for audit logging.
"""
from celery import shared_task
from django.utils import timezone


@shared_task
def log_audit(tenant_id, action, actor_user_id=None, actor_agent_id=None,
              related_object_type='', related_object_id=None, data=None,
              ip_address=None, user_agent=''):
    """
    Create an audit log entry.
    """
    from apps.audit.models import AuditLog
    from apps.tenants.models import Tenant
    
    tenant = Tenant.objects.get(id=tenant_id)
    
    audit_entry = AuditLog.objects.create(
        tenant=tenant,
        action=action,
        actor_user_id=actor_user_id,
        actor_agent_id=actor_agent_id,
        related_object_type=related_object_type,
        related_object_id=related_object_id,
        data=data or {},
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    return audit_entry.id


@shared_task
def create_checkpoint():
    """
    Create audit checkpoints for all tenants.
    """
    from apps.audit.models import AuditLog, AuditCheckpoint
    from apps.tenants.models import Tenant
    import hashlib
    import json
    
    checkpoints_created = 0
    
    for tenant in Tenant.objects.filter(is_active=True):
        # Get the last entry
        last_entry = AuditLog.objects.filter(tenant=tenant).order_by('-sequence_number').first()
        
        if not last_entry:
            continue
        
        # Count entries
        entry_count = AuditLog.objects.filter(tenant=tenant).count()
        
        # Create checkpoint hash
        checkpoint_data = {
            'tenant_id': tenant.id,
            'last_sequence_number': last_entry.sequence_number,
            'last_entry_hash': last_entry.entry_hash,
            'entry_count': entry_count,
            'timestamp': timezone.now().isoformat()
        }
        checkpoint_hash = hashlib.sha256(
            json.dumps(checkpoint_data, sort_keys=True).encode()
        ).hexdigest()
        
        # Create checkpoint
        checkpoint = AuditCheckpoint.objects.create(
            tenant=tenant,
            last_sequence_number=last_entry.sequence_number,
            last_entry_hash=last_entry.entry_hash,
            entry_count=entry_count,
            checkpoint_hash=checkpoint_hash
        )
        
        # TODO: Upload to external storage (S3, etc.)
        # checkpoint.external_storage_ref = upload_to_s3(checkpoint_data)
        # checkpoint.save()
        
        checkpoints_created += 1
    
    return f"Created {checkpoints_created} audit checkpoints"


@shared_task
def verify_audit_chain(tenant_id):
    """
    Verify the integrity of the audit log hash chain for a tenant.
    """
    from apps.audit.models import AuditLog
    from apps.tenants.models import Tenant
    
    tenant = Tenant.objects.get(id=tenant_id)
    entries = AuditLog.objects.filter(tenant=tenant).order_by('sequence_number')
    
    issues = []
    previous_hash = '0' * 64  # Genesis
    
    for entry in entries:
        # Check previous hash matches
        if entry.previous_hash != previous_hash:
            issues.append({
                'sequence': entry.sequence_number,
                'issue': 'Previous hash mismatch',
                'expected': previous_hash,
                'actual': entry.previous_hash
            })
        
        # Verify entry hash
        expected_hash = entry.generate_hash()
        if entry.entry_hash != expected_hash:
            issues.append({
                'sequence': entry.sequence_number,
                'issue': 'Entry hash mismatch',
                'expected': expected_hash,
                'actual': entry.entry_hash
            })
        
        previous_hash = entry.entry_hash
    
    return {
        'tenant_id': tenant_id,
        'total_entries': entries.count(),
        'issues_found': len(issues),
        'issues': issues
    }
