"""
Execution models for action execution tracking.
"""
from django.db import models


class Execution(models.Model):
    """
    Record of an action execution attempt.
    One ProposedAction can have multiple execution attempts (retries).
    """
    STATUS_QUEUED = 'queued'
    STATUS_EXECUTING = 'executing'
    STATUS_EXECUTED = 'executed'
    STATUS_FAILED = 'failed'
    STATUS_MANUAL_REVIEW = 'manual_review'
    STATUS_RECONCILED = 'reconciled'
    
    STATUS_CHOICES = [
        (STATUS_QUEUED, 'Queued'),
        (STATUS_EXECUTING, 'Executing'),
        (STATUS_EXECUTED, 'Executed'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_MANUAL_REVIEW, 'Manual Review'),
        (STATUS_RECONCILED, 'Reconciled'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='executions'
    )
    
    # Linked action
    proposed_action = models.ForeignKey(
        'actions.ProposedAction',
        on_delete=models.CASCADE,
        related_name='executions'
    )
    
    # Execution details
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_QUEUED)
    attempt_number = models.IntegerField(default=1)
    
    # Results
    external_reference = models.CharField(
        max_length=255,
        blank=True,
        help_text="Reference from external system (message ID, transaction ID, etc.)"
    )
    result_data = models.JSONField(
        default=dict,
        help_text="Complete execution result"
    )
    error_message = models.TextField(blank=True)
    
    # Executor
    executed_by_user = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='executed_actions'
    )
    
    # Timestamps
    queued_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'executions'
        ordering = ['-queued_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['proposed_action', 'attempt_number']),
        ]
        
    def __str__(self):
        return f"Execution #{self.attempt_number} - {self.proposed_action.action_type} - {self.get_status_display()}"
