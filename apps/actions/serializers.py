"""Serializers for actions app."""
from rest_framework import serializers
from .models import AgentIdentity, ProposedAction


class AgentIdentitySerializer(serializers.ModelSerializer):
    """Serializer for AgentIdentity model."""
    
    class Meta:
        model = AgentIdentity
        fields = ['id', 'agent_type', 'phone', 'email', 'api_key_hash', 
                  'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'api_key_hash', 'created_at', 'updated_at']


class ProposedActionSerializer(serializers.ModelSerializer):
    """Serializer for ProposedAction model."""
    requested_by_name = serializers.CharField(source='requested_by.first_name', 
                                              read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.first_name', 
                                            read_only=True)
    
    class Meta:
        model = ProposedAction
        fields = ['id', 'case', 'agent_identity', 'action_type', 'risk_level', 
                  'payload', 'payload_digest', 'status', 'requested_by', 
                  'requested_by_name', 'approved_by', 'approved_by_name', 
                  'approved_digest', 'expires_at', 'rejection_reason', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'payload_digest', 'status', 'requested_by', 
                            'approved_by', 'approved_digest', 'rejection_reason',
                            'created_at', 'updated_at']


class ProposedActionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for action lists."""
    
    class Meta:
        model = ProposedAction
        fields = ['id', 'action_type', 'risk_level', 'status', 'expires_at', 
                  'created_at']
        read_only_fields = ['id', 'status', 'created_at']


class ActionApprovalSerializer(serializers.Serializer):
    """Serializer for approving actions."""
    pass  # No additional fields needed


class ActionRejectionSerializer(serializers.Serializer):
    """Serializer for rejecting actions."""
    reason = serializers.CharField(required=True, max_length=500)
