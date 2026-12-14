"""Views for payments app."""
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from .models import Payment
from .serializers import (PaymentSerializer, PaymentListSerializer, 
                          PaymentEvidenceSerializer)
from .tasks import verify_payment


class PaymentViewSet(mixins.CreateModelMixin,
                     mixins.RetrieveModelMixin,
                     mixins.ListModelMixin,
                     viewsets.GenericViewSet):
    """ViewSet for Payment model (read-only + create)."""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Use list serializer for list action."""
        if self.action == 'list':
            return PaymentListSerializer
        return PaymentSerializer
    
    def get_queryset(self):
        """Filter by user's tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        queryset = Payment.objects.filter(tenant=tenant)
        
        # Filter by status if provided
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset
    
    def perform_create(self, serializer):
        """Create payment with tenant at tier 1 (observed)."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save(
            tenant=tenant,
            status='observed',
            evidence_tier=1
        )
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='payment_observed',
            resource_type='payment',
            resource_id=str(serializer.instance.id),
            detail={'reference': serializer.instance.reference}
        )
    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Request verification of a payment."""
        payment = self.get_object()
        
        if payment.status == 'observed':
            payment.status = 'pending_verification'
            payment.save()
            
            # Queue verification task
            verify_payment.apply_async(
                args=[payment.id],
                queue='execution'
            )
            
            # Audit log
            tenant = request.user.memberships.select_related('tenant').first().tenant
            from apps.audit.models import AuditLog
            AuditLog.create_log(
                tenant=tenant,
                actor=request.user.email,
                verb='verification_requested',
                resource_type='payment',
                resource_id=str(payment.id)
            )
        
        return Response(
            PaymentSerializer(payment).data,
            status=status.HTTP_202_ACCEPTED
        )
    
    @action(detail=True, methods=['get'])
    def evidence(self, request, pk=None):
        """Get detailed evidence for a payment."""
        payment = self.get_object()
        
        data = {
            'tier': payment.evidence_tier,
            'status': payment.status,
            'evidence': payment.evidence
        }
        
        serializer = PaymentEvidenceSerializer(data)
        return Response(serializer.data)
