"""Serializers for cases app."""
from rest_framework import serializers
from .models import Case
from apps.contacts.serializers import ContactSerializer


class CaseSerializer(serializers.ModelSerializer):
    """Serializer for Case model."""
    contact_detail = ContactSerializer(source='contact', read_only=True)
    
    class Meta:
        model = Case
        fields = ['id', 'contact', 'contact_detail', 'title', 'description', 
                  'status', 'priority', 'ai_summary', 'last_message_at', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'ai_summary', 'last_message_at', 
                            'created_at', 'updated_at']


class CaseListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for case lists."""
    contact_name = serializers.CharField(source='contact.name', read_only=True)
    
    class Meta:
        model = Case
        fields = ['id', 'contact', 'contact_name', 'title', 'status', 
                  'priority', 'created_at']
        read_only_fields = ['id', 'created_at']
