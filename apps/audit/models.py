"""
Audit models for tamper-evident logging.
Every important action leaves an append-only audit trail.
"""
from django.db import models
from django.conf import settings
import hashlib
import json


class AuditLog(models.Model):
    """
    Append-only audit log with hash chain.
    Each entry includes a hash of the previous entry for tamper detection.
    """
    ACTION_USER_LOGIN = 'user_login'
    ACTION_USER_LOGOUT = 'user_logout'
    ACTION_ACTION_PROPOSED = 'action_proposed'
    ACTION_ACTION_APPROVED = 'action_approved'
    ACTION_ACTION_REJECTED = 'action_rejected'
    ACTION_ACTION_EXECUTED = 'action_executed'
    ACTION_PAYMENT_RECEIVED = 'payment_received'
    ACTION_PAYMENT_VERIFIED = 'payment_verified'
    ACTION_CASE_CREATED = 'case_created'
    ACTION_CASE_UPDATED = 'case_updated'
    ACTION_TENANT_SETTINGS_CHANGED = 'tenant_settings_changed'
    
    ACTION_CHOICES = [
        (ACTION_USER_LOGIN, 'User Login'),
        (ACTION_USER_LOGOUT, 'User Logout'),
        (ACTION_ACTION_PROPOSED, 'Action Proposed'),
        (ACTION_ACTION_APPROVED, 'Action Approved'),
        (ACTION_ACTION_REJECTED, 'Action Rejected'),
        (ACTION_ACTION_EXECUTED, 'Action Executed'),
        (ACTION_PAYMENT_RECEIVED, 'Payment Received'),
        (ACTION_PAYMENT_VERIFIED, 'Payment Verified'),
        (ACTION_CASE_CREATED, 'Case Created'),
        (ACTION_CASE_UPDATED, 'Case Updated'),
        (ACTION_TENANT_SETTINGS_CHANGED, 'Tenant Settings Changed'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )
    
    # Audit entry identity
    sequence_number = models.BigIntegerField(
        help_text="Sequential number within the tenant"
    )
    
    # Action details
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    actor_agent = models.ForeignKey(
        'actions.AgentIdentity',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    
    # Related objects
    related_object_type = models.CharField(max_length=50, blank=True)
    related_object_id = models.BigIntegerField(null=True, blank=True)
    
    # Audit data
    data = models.JSONField(
        default=dict,
        help_text="Complete audit data for this action"
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Hash chain
    entry_hash = models.CharField(
        max_length=64,
        help_text="SHA-256 hash of this entry"
    )
    previous_hash = models.CharField(
        max_length=64,
        help_text="Hash of the previous entry in the chain"
    )
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = 'audit_logs'
        ordering = ['sequence_number']
        indexes = [
            models.Index(fields=['tenant', 'created_at']),
            models.Index(fields=['tenant', 'sequence_number']),
            models.Index(fields=['action']),
            models.Index(fields=['related_object_type', 'related_object_id']),
        ]
        unique_together = [('tenant', 'sequence_number')]
        
    def __str__(self):
        return f"#{self.sequence_number} - {self.get_action_display()}"
    
    def save(self, *args, **kwargs):
        if not self.sequence_number:
            # Get the last sequence number for this tenant
            last_entry = AuditLog.objects.filter(
                tenant=self.tenant
            ).order_by('-sequence_number').first()
            
            if last_entry:
                self.sequence_number = last_entry.sequence_number + 1
                self.previous_hash = last_entry.entry_hash
            else:
                self.sequence_number = 1
                self.previous_hash = '0' * 64  # Genesis entry
        
        # Generate hash for this entry
        if not self.entry_hash:
            self.entry_hash = self.generate_hash()
        
        super().save(*args, **kwargs)
    
    def generate_hash(self):
        """Generate SHA-256 hash of this entry."""
        data = {
            'tenant_id': self.tenant_id,
            'sequence_number': self.sequence_number,
            'action': self.action,
            'actor_user_id': self.actor_user_id,
            'actor_agent_id': self.actor_agent_id,
            'related_object_type': self.related_object_type,
            'related_object_id': self.related_object_id,
            'data': self.data,
            'previous_hash': self.previous_hash,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()


class AuditCheckpoint(models.Model):
    """
    Periodic checkpoint of audit log state.
    Copied to external storage for tamper detection.
    """
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='audit_checkpoints'
    )
    
    # Checkpoint details
    last_sequence_number = models.BigIntegerField()
    last_entry_hash = models.CharField(max_length=64)
    entry_count = models.IntegerField()
    
    # Checkpoint hash (for external verification)
    checkpoint_hash = models.CharField(max_length=64, unique=True)
    
    # External storage reference
    external_storage_ref = models.CharField(
        max_length=255,
        blank=True,
        help_text="Reference to externally stored checkpoint"
    )
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'audit_checkpoints'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'created_at']),
        ]
        
    def __str__(self):
        return f"Checkpoint at #{self.last_sequence_number} ({self.created_at})"
