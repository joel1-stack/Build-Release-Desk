"""Serializers for contacts app."""
from rest_framework import serializers
from .models import Contact


class ContactSerializer(serializers.ModelSerializer):
    """Serializer for Contact model."""
    
    class Meta:
        model = Contact
        fields = ['id', 'name', 'email', 'phone', 'company', 'notes', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
