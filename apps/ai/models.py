"""
AI models for tracking AI usage and costs.
"""
from django.db import models


class AITask(models.Model):
    """
    Record of each AI task for cost tracking and monitoring.
    """
    TASK_CLASSIFY = 'classify'
    TASK_SUMMARIZE = 'summarize'
    TASK_DRAFT_REPLY = 'draft_reply'
    TASK_EXTRACT_INFO = 'extract_info'
    TASK_ANALYZE = 'analyze'
    
    TASK_TYPE_CHOICES = [
        (TASK_CLASSIFY, 'Classify'),
        (TASK_SUMMARIZE, 'Summarize'),
        (TASK_DRAFT_REPLY, 'Draft Reply'),
        (TASK_EXTRACT_INFO, 'Extract Information'),
        (TASK_ANALYZE, 'Analyze'),
    ]
    
    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_FAILED, 'Failed'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='ai_tasks'
    )
    
    # Task details
    task_type = models.CharField(max_length=30, choices=TASK_TYPE_CHOICES)
    model_used = models.CharField(max_length=100)
    
    # Related objects
    event = models.ForeignKey(
        'events.Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_tasks'
    )
    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_tasks'
    )
    
    # Input/Output
    input_data = models.JSONField()
    output_data = models.JSONField(default=dict)
    
    # Usage and cost
    input_tokens = models.IntegerField(default=0)
    output_tokens = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    estimated_cost_usd = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=0.0
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    error_message = models.TextField(blank=True)
    
    # Timing
    duration_ms = models.IntegerField(null=True, blank=True, help_text="Duration in milliseconds")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'ai_tasks'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['task_type']),
        ]
        
    def __str__(self):
        return f"{self.get_task_type_display()} - {self.get_status_display()}"


class AISpendTracker(models.Model):
    """
    Daily AI spending tracker per tenant.
    """
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='ai_spend_trackers'
    )
    
    date = models.DateField()
    total_tasks = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    total_cost_usd = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    
    # Cap tracking
    cap_reached = models.BooleanField(default=False)
    cap_reached_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_spend_trackers'
        unique_together = [('tenant', 'date')]
        ordering = ['-date']
        
    def __str__(self):
        return f"{self.tenant.name} - {self.date} - ${self.total_cost_usd}"
