"""Serializers for payments app."""
from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment model."""
    
    class Meta:
        model = Payment
        fields = ['id', 'reference', 'amount', 'currency', 'status', 
                  'evidence_tier', 'evidence', 'contact', 'case', 
                  'verified_at', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'evidence_tier', 'evidence', 
                            'verified_at', 'created_at', 'updated_at']


class PaymentListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for payment lists."""
    
    class Meta:
        model = Payment
        fields = ['id', 'reference', 'amount', 'currency', 'status', 
                  'evidence_tier', 'created_at']
        read_only_fields = ['id', 'status', 'evidence_tier', 'created_at']


class PaymentEvidenceSerializer(serializers.Serializer):
    """Serializer for payment evidence details."""
    tier = serializers.IntegerField()
    status = serializers.CharField()
    evidence = serializers.JSONField()
