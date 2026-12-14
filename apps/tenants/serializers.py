"""Serializers for tenants app."""
from rest_framework import serializers
from .models import Tenant, TenantMembership


class TenantSerializer(serializers.ModelSerializer):
    """Serializer for Tenant model."""
    
    class Meta:
        model = Tenant
        fields = ['id', 'name', 'webhook_token', 'created_at', 'updated_at', 'is_active']
        read_only_fields = ['id', 'webhook_token', 'created_at', 'updated_at']


class TenantMembershipSerializer(serializers.ModelSerializer):
    """Serializer for TenantMembership model."""
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.first_name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    
    class Meta:
        model = TenantMembership
        fields = ['id', 'user', 'user_email', 'user_name', 'tenant', 'tenant_name', 
                  'role', 'joined_at']
        read_only_fields = ['id', 'joined_at']
