"""
Payment models for transaction tracking and verification.
"""
from django.db import models


class Payment(models.Model):
    """
    Payment record with evidence-based verification.
    Never mark as verified solely by AI.
    """
    # Evidence tiers (from business document)
    TIER_1_SCREENSHOT = 1  # Customer screenshot
    TIER_2_FORWARDED_SMS = 2  # Forwarded message
    TIER_3_CALLBACK = 3  # Daraja callback received
    TIER_4_PROVIDER_QUERY = 4  # Provider status confirmed
    TIER_5_RECONCILED = 5  # Statement reconciled
    
    EVIDENCE_TIER_CHOICES = [
        (TIER_1_SCREENSHOT, 'Customer Screenshot'),
        (TIER_2_FORWARDED_SMS, 'Forwarded SMS'),
        (TIER_3_CALLBACK, 'Provider Callback'),
        (TIER_4_PROVIDER_QUERY, 'Provider Query'),
        (TIER_5_RECONCILED, 'Reconciled Statement'),
    ]
    
    STATUS_RECEIVED = 'received'
    STATUS_PENDING_VERIFICATION = 'pending_verification'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_REJECTED = 'rejected'
    STATUS_REVERSED = 'reversed'
    STATUS_DISPUTED = 'disputed'
    
    STATUS_CHOICES = [
        (STATUS_RECEIVED, 'Received'),
        (STATUS_PENDING_VERIFICATION, 'Pending Verification'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_REVERSED, 'Reversed'),
        (STATUS_DISPUTED, 'Disputed'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='payments'
    )
    
    # Related records
    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    contact = models.ForeignKey(
        'contacts.Contact',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    event = models.ForeignKey(
        'events.Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    
    # Payment identity
    receipt_number = models.CharField(
        max_length=100,
        unique=True,
        help_text="M-Pesa receipt number or unique transaction ID"
    )
    external_reference = models.CharField(max_length=100, blank=True)
    
    # Payment details
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    
    # Payer information
    payer_phone = models.CharField(max_length=20, blank=True)
    payer_name = models.CharField(max_length=255, blank=True)
    
    # Payment method
    payment_method = models.CharField(max_length=50, default='mpesa')
    
    # Verification
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_RECEIVED)
    evidence_tier = models.IntegerField(
        choices=EVIDENCE_TIER_CHOICES,
        default=TIER_1_SCREENSHOT
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_payments'
    )
    
    # Evidence data
    evidence_data = models.JSONField(
        default=dict,
        help_text="Evidence supporting this payment (callbacks, queries, etc.)"
    )
    
    # Notes
    notes = models.TextField(blank=True)
    
    # Timestamps
    payment_date = models.DateTimeField(help_text="When the payment was made")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments'
        ordering = ['-payment_date']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['receipt_number']),
            models.Index(fields=['case']),
            models.Index(fields=['payer_phone']),
        ]
        
    def __str__(self):
        return f"{self.receipt_number} - {self.amount} {self.currency}"
    
    def can_release_goods(self):
        """
        Determine if this payment evidence is sufficient to release goods.
        Business rule: Tier 4+ and confirmed status.
        """
        return (
            self.status == self.STATUS_CONFIRMED and
            self.evidence_tier >= self.TIER_4_PROVIDER_QUERY
        )
