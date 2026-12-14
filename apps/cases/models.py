"""
Case models for continuous business matter tracking.
One case = one continuous customer relationship or transaction.
"""
from django.db import models


class Case(models.Model):
    """
    A Case is a continuous record of one business matter.
    It connects conversations, proposals, invoices, payments, and decisions.
    """
    STATUS_OPEN = 'open'
    STATUS_PENDING = 'pending'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_PENDING, 'Pending'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='cases'
    )
    
    # Related contact
    contact = models.ForeignKey(
        'contacts.Contact',
        on_delete=models.CASCADE,
        related_name='cases'
    )
    
    # Case identity
    case_number = models.CharField(max_length=50, unique=True, help_text="Human-readable case ID")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Status and priority
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    priority = models.IntegerField(default=3, help_text="1=highest, 5=lowest")
    
    # AI-generated summary (institutional memory)
    summary = models.TextField(
        blank=True,
        help_text="Running AI-generated summary of the case history"
    )
    
    # Business details
    estimated_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Estimated transaction value"
    )
    
    # Assignment
    assigned_to = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_cases'
    )
    
    # Important dates
    due_date = models.DateField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'cases'
        ordering = ['-last_activity_at']
        indexes = [
            models.Index(fields=['tenant', 'status', 'last_activity_at']),
            models.Index(fields=['case_number']),
            models.Index(fields=['contact', 'status']),
        ]
        
    def __str__(self):
        return f"{self.case_number} - {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.case_number:
            # Generate case number: CASE-YYYYMM-NNNN
            from django.utils import timezone
            now = timezone.now()
            prefix = f"CASE-{now.strftime('%Y%m')}"
            
            # Get the last case number for this month
            last_case = Case.objects.filter(
                case_number__startswith=prefix
            ).order_by('-case_number').first()
            
            if last_case:
                last_num = int(last_case.case_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.case_number = f"{prefix}-{new_num:04d}"
        
        super().save(*args, **kwargs)
