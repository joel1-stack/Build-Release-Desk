"""
Action models for proposed actions and approvals.
This is the Action Record from the business document.
"""
from django.db import models
from django.utils import timezone
import hashlib
import json


class AgentIdentity(models.Model):
    """
    Agent identity with scoped permissions.
    Each agent has specific allowed actions and limits.
    """
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='agent_identities'
    )
    
    # Identity
    name = models.CharField(max_length=100, help_text="Agent name")
    agent_type = models.CharField(max_length=50, default='assistant')
    
    # Permissions (list of allowed action types)
    allowed_actions = models.JSONField(
        default=list,
        help_text="List of action types this agent can propose"
    )
    
    # Limits
    daily_spend_limit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=10.00,
        help_text="Daily AI spending limit in USD"
    )
    daily_action_limit = models.IntegerField(
        default=100,
        help_text="Maximum actions per day"
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'agent_identities'
        unique_together = [('tenant', 'name')]
        
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"


class ProposedAction(models.Model):
    """
    The Action Record: a proposed action awaiting approval.
    Binds trigger, evidence, policy, approval, and execution.
    """
    # Risk levels
    RISK_LOW = 'low'  # Auto-approve (summarize, classify, draft)
    RISK_MEDIUM = 'medium'  # One-tap approval (send message, create task)
    RISK_HIGH = 'high'  # Evidence + approval required (release, refund)
    
    RISK_CHOICES = [
        (RISK_LOW, 'Low Risk'),
        (RISK_MEDIUM, 'Medium Risk'),
        (RISK_HIGH, 'High Risk'),
    ]
    
    # Status
    STATUS_PROPOSED = 'proposed'
    STATUS_PENDING_APPROVAL = 'pending_approval'
    STATUS_APPROVED = 'approved'
    STATUS_AUTO_APPROVED = 'auto_approved'
    STATUS_REJECTED = 'rejected'
    STATUS_EXPIRED = 'expired'
    
    STATUS_CHOICES = [
        (STATUS_PROPOSED, 'Proposed'),
        (STATUS_PENDING_APPROVAL, 'Pending Approval'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_AUTO_APPROVED, 'Auto-Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_EXPIRED, 'Expired'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='proposed_actions'
    )
    
    # Trigger
    event = models.ForeignKey(
        'events.Event',
        on_delete=models.CASCADE,
        related_name='proposed_actions'
    )
    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proposed_actions'
    )
    
    # Action details
    action_type = models.CharField(
        max_length=50,
        help_text="Type of action (send_message, release_goods, refund, etc.)"
    )
    action_payload = models.JSONField(
        help_text="Exact action parameters"
    )
    action_digest = models.CharField(
        max_length=64,
        help_text="SHA-256 hash of the action payload for tamper detection"
    )
    
    # Risk and policy
    risk_level = models.CharField(max_length=20, choices=RISK_CHOICES)
    policy_version = models.CharField(max_length=50, default='v1.0')
    policy_result = models.JSONField(
        default=dict,
        help_text="Result of deterministic policy evaluation"
    )
    
    # Proposer
    proposed_by_agent = models.ForeignKey(
        AgentIdentity,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proposed_actions'
    )
    proposed_by_user = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proposed_actions'
    )
    
    # Approval
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_PROPOSED)
    approved_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_actions'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Approval is only valid until this time"
    )
    rejection_reason = models.TextField(blank=True)
    
    # Evidence links
    required_payment = models.ForeignKey(
        'payments.Payment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gated_actions',
        help_text="Payment that must be verified before execution"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'proposed_actions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status', 'risk_level']),
            models.Index(fields=['case']),
            models.Index(fields=['approved_by']),
        ]
        
    def __str__(self):
        return f"{self.action_type} - {self.get_status_display()}"
    
    def save(self, *args, **kwargs):
        # Generate digest on creation or if payload changes
        if not self.action_digest or self.pk is None:
            self.action_digest = self.generate_digest()
        
        # Set expiry time (24 hours from approval for medium/high risk)
        if self.approved_at and not self.approval_expires_at:
            if self.risk_level in [self.RISK_MEDIUM, self.RISK_HIGH]:
                self.approval_expires_at = self.approved_at + timezone.timedelta(hours=24)
        
        super().save(*args, **kwargs)
    
    def generate_digest(self):
        """Generate SHA-256 digest of the action payload."""
        payload_str = json.dumps(self.action_payload, sort_keys=True)
        return hashlib.sha256(payload_str.encode()).hexdigest()
    
    def is_approved_and_valid(self):
        """Check if action is approved and approval hasn't expired."""
        if self.status not in [self.STATUS_APPROVED, self.STATUS_AUTO_APPROVED]:
            return False
        
        if self.approval_expires_at and timezone.now() > self.approval_expires_at:
            return False
        
        # Verify digest hasn't changed
        if self.generate_digest() != self.action_digest:
            return False
        
        # Check required payment if any
        if self.required_payment:
            if not self.required_payment.can_release_goods():
                return False
        
        return True
