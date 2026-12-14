"""
Event models for incoming business events.
Every external event (WhatsApp, M-Pesa, email) is stored as an Event.
"""
from django.db import models
from django.conf import settings


class Event(models.Model):
    """
    Raw event from external sources.
    Stored before processing for idempotency and audit.
    """
    SOURCE_WHATSAPP = 'whatsapp'
    SOURCE_MPESA = 'mpesa'
    SOURCE_EMAIL = 'email'
    SOURCE_SYSTEM = 'system'
    
    SOURCE_CHOICES = [
        (SOURCE_WHATSAPP, 'WhatsApp'),
        (SOURCE_MPESA, 'M-Pesa'),
        (SOURCE_EMAIL, 'Email'),
        (SOURCE_SYSTEM, 'System'),
    ]
    
    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_PROCESSED = 'processed'
    STATUS_FAILED = 'failed'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_PROCESSED, 'Processed'),
        (STATUS_FAILED, 'Failed'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='events'
    )
    
    # Event identity
    external_id = models.CharField(
        max_length=255,
        help_text="Unique ID from the external system"
    )
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    event_type = models.CharField(max_length=50, help_text="Specific event type (message, payment, callback)")
    
    # Raw payload (for audit and replay)
    raw_payload = models.JSONField(help_text="Complete raw event data")
    
    # Processing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    processed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)
    
    # Relationships
    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='events'
    )
    
    # Timestamps
    received_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'events'
        ordering = ['-received_at']
        unique_together = [('tenant', 'external_id', 'source')]
        indexes = [
            models.Index(fields=['tenant', 'status', 'received_at']),
            models.Index(fields=['external_id', 'source']),
        ]
        
    def __str__(self):
        return f"{self.source} - {self.event_type} - {self.external_id}"
