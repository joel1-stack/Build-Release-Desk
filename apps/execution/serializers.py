"""Serializers for execution app."""
from rest_framework import serializers
from .models import Execution


class ExecutionSerializer(serializers.ModelSerializer):
    """Serializer for Execution model."""
    action_type = serializers.CharField(source='action.action_type', read_only=True)
    
    class Meta:
        model = Execution
        fields = ['id', 'action', 'action_type', 'status', 'result', 
                  'error_message', 'retry_count', 'started_at', 'completed_at', 
                  'created_at']
        read_only_fields = ['id', 'status', 'result', 'error_message', 
                            'retry_count', 'started_at', 'completed_at', 
                            'created_at']


class ExecutionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for execution lists."""
    action_type = serializers.CharField(source='action.action_type', read_only=True)
    
    class Meta:
        model = Execution
        fields = ['id', 'action', 'action_type', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']
