from rest_framework import serializers
from .models import Tenant, TenantMembership


class TenantSerializer(serializers.ModelSerializer):
    """Serializer for Tenant model."""
    
    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'slug', 'business_name', 'contact_email',
            'contact_phone', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']


class TenantMembershipSerializer(serializers.ModelSerializer):
    """Serializer for TenantMembership model."""
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = TenantMembership
        fields = [
            'id', 'user', 'user_email', 'user_name', 'tenant',
            'role', 'is_active', 'joined_at'
        ]
        read_only_fields = ['id', 'joined_at']
