"""Serializers for audit app."""
from rest_framework import serializers
from .models import AuditLog, AuditCheckpoint


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AuditLog model."""
    
    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'verb', 'resource_type', 'resource_id', 
                  'detail', 'previous_hash', 'current_hash', 'created_at']
        read_only_fields = ['id', 'previous_hash', 'current_hash', 'created_at']


class AuditLogListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for audit log lists."""
    
    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'verb', 'resource_type', 'resource_id', 
                  'created_at']
        read_only_fields = ['id', 'created_at']


class AuditCheckpointSerializer(serializers.ModelSerializer):
    """Serializer for AuditCheckpoint model."""
    
    class Meta:
        model = AuditCheckpoint
        fields = ['id', 'checkpoint_hash', 'entry_count', 'created_at']
        read_only_fields = ['id', 'checkpoint_hash', 'entry_count', 'created_at']
