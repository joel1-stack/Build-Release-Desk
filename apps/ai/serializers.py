"""Serializers for AI app."""
from rest_framework import serializers
from .models import AITask, AISpendTracker


class AITaskSerializer(serializers.ModelSerializer):
    """Serializer for AITask model."""
    
    class Meta:
        model = AITask
        fields = ['id', 'task_type', 'status', 'case', 'input_data', 
                  'result', 'error_message', 'token_usage', 'cost_usd', 
                  'started_at', 'completed_at', 'created_at']
        read_only_fields = ['id', 'status', 'result', 'error_message', 
                            'token_usage', 'cost_usd', 'started_at', 
                            'completed_at', 'created_at']


class AITaskListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for AI task lists."""
    
    class Meta:
        model = AITask
        fields = ['id', 'task_type', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']


class AISpendTrackerSerializer(serializers.ModelSerializer):
    """Serializer for AISpendTracker model."""
    
    class Meta:
        model = AISpendTracker
        fields = ['id', 'date', 'total_cost_usd', 'total_tokens', 'task_count', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'date', 'total_cost_usd', 'total_tokens', 
                            'task_count', 'created_at', 'updated_at']
