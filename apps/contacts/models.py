"""
Contact models for customers and suppliers.
"""
from django.db import models


class Contact(models.Model):
    """
    A contact represents a customer, supplier, or partner.
    """
    TYPE_CUSTOMER = 'customer'
    TYPE_SUPPLIER = 'supplier'
    TYPE_PARTNER = 'partner'
    
    TYPE_CHOICES = [
        (TYPE_CUSTOMER, 'Customer'),
        (TYPE_SUPPLIER, 'Supplier'),
        (TYPE_PARTNER, 'Partner'),
    ]
    
    # Tenant isolation
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='contacts'
    )
    
    # Basic information
    name = models.CharField(max_length=255)
    contact_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_CUSTOMER)
    
    # Contact details
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    whatsapp_phone = models.CharField(max_length=20, blank=True, help_text="WhatsApp number")
    
    # Business details
    company_name = models.CharField(max_length=255, blank=True)
    tax_id = models.CharField(max_length=50, blank=True)
    
    # Additional information
    notes = models.TextField(blank=True)
    tags = models.JSONField(default=list, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'contacts'
        ordering = ['name']
        indexes = [
            models.Index(fields=['tenant', 'contact_type']),
            models.Index(fields=['phone']),
            models.Index(fields=['whatsapp_phone']),
        ]
        
    def __str__(self):
        return f"{self.name} ({self.get_contact_type_display()})"
