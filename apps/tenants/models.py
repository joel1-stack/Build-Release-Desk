"""
Tenant models for multi-tenant workspace isolation.
Every business gets one Tenant (workspace).
"""
from django.db import models
from django.utils.text import slugify
from django.conf import settings


class Tenant(models.Model):
    """
    A Tenant represents a business workspace.
    All data is scoped to a tenant.
    """
    name = models.CharField(max_length=255, help_text="Workspace name")
    slug = models.SlugField(max_length=255, unique=True, help_text="URL-safe identifier")
    business_name = models.CharField(max_length=255, help_text="Legal business name")
    
    # Contact information
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True)
    
    # Settings and limits
    is_active = models.BooleanField(default=True)
    daily_ai_spend_cap = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=50.00,
        help_text="Daily AI spending limit in USD"
    )
    
    # Integration credentials (encrypted)
    whatsapp_phone_number_id = models.CharField(max_length=255, blank=True)
    whatsapp_access_token = models.TextField(blank=True)  # Encrypted
    mpesa_shortcode = models.CharField(max_length=20, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tenants'
        ordering = ['name']
        
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class TenantMembership(models.Model):
    """
    Links users to tenants with roles.
    A user can belong to multiple tenants.
    """
    ROLE_OWNER = 'owner'
    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_MEMBER = 'member'
    
    ROLE_CHOICES = [
        (ROLE_OWNER, 'Owner'),
        (ROLE_ADMIN, 'Administrator'),
        (ROLE_MANAGER, 'Manager'),
        (ROLE_MEMBER, 'Member'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tenant_memberships'
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='memberships'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tenant_memberships'
        unique_together = [('user', 'tenant')]
        ordering = ['joined_at']
        
    def __str__(self):
        return f"{self.user.email} - {self.tenant.name} ({self.role})"
