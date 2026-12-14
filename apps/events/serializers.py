"""Serializers for events app."""
from rest_framework import serializers
from .models import Event


class EventSerializer(serializers.ModelSerializer):
    """Serializer for Event model."""
    
    class Meta:
        model = Event
        fields = ['id', 'source', 'event_type', 'external_id', 'payload', 
                  'status', 'case', 'processed_at', 'created_at']
        read_only_fields = ['id', 'status', 'processed_at', 'created_at']


class EventListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for event lists."""
    
    class Meta:
        model = Event
        fields = ['id', 'source', 'event_type', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']
