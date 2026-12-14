"""Views for actions app."""
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from django.db import transaction
from .models import ProposedAction
from .serializers import (ProposedActionSerializer, ProposedActionListSerializer,
                          ActionApprovalSerializer, ActionRejectionSerializer)
from libs.policy import PolicyEngine


class ProposedActionViewSet(viewsets.ModelViewSet):
    """ViewSet for ProposedAction model."""
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    
    def get_serializer_class(self):
        """Use list serializer for list action."""
        if self.action == 'list':
            return ProposedActionListSerializer
        elif self.action == 'approve':
            return ActionApprovalSerializer
        elif self.action == 'reject':
            return ActionRejectionSerializer
        return ProposedActionSerializer
    
    def get_queryset(self):
        """Filter by user's tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        queryset = ProposedAction.objects.filter(tenant=tenant)
        
        # Filter by status if provided
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset
    
    def perform_create(self, serializer):
        """Create action with tenant and requested_by."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save(
            tenant=tenant,
            requested_by=self.request.user
        )
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='action_proposed',
            resource_type='action',
            resource_id=str(serializer.instance.id),
            detail={'action_type': serializer.instance.action_type}
        )
    
    def perform_update(self, serializer):
        """Update action and void approval if payload changed."""
        old_digest = serializer.instance.payload_digest
        instance = serializer.save()
        
        if instance.payload_digest != old_digest and instance.status == 'approved':
            # Payload changed: approval is void
            instance.status = 'pending'
            instance.approved_digest = ''
            instance.approved_by = None
            instance.save()
            
            # Audit log
            tenant = self.request.user.memberships.select_related('tenant').first().tenant
            from apps.audit.models import AuditLog
            AuditLog.create_log(
                tenant=tenant,
                actor=self.request.user.email,
                verb='approval_voided',
                resource_type='action',
                resource_id=str(instance.id),
                detail={'reason': 'payload_changed'}
            )
        else:
            # Normal update
            tenant = self.request.user.memberships.select_related('tenant').first().tenant
            from apps.audit.models import AuditLog
            AuditLog.create_log(
                tenant=tenant,
                actor=self.request.user.email,
                verb='updated',
                resource_type='action',
                resource_id=str(instance.id)
            )
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve an action."""
        action = self.get_object()
        tenant = request.user.memberships.select_related('tenant').first().tenant
        
        # Policy checks
        policy = PolicyEngine(tenant)
        if policy.kill_switch_active():
            raise ValidationError("Kill switch is active. All approvals are blocked.")
        
        if action.status != 'pending':
            raise ValidationError("Only pending actions can be approved.")
        
        if action.expires_at < timezone.now():
            action.status = 'expired'
            action.save()
            raise ValidationError("This approval request has expired.")
        
        # Approve
        action.status = 'approved'
        action.approved_by = request.user
        action.approved_digest = action.payload_digest
        action.save()
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='approved',
            resource_type='action',
            resource_id=str(action.id),
            detail={'digest': action.payload_digest}
        )
        
        return Response(ProposedActionSerializer(action).data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject an action."""
        serializer = ActionRejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        action = self.get_object()
        reason = serializer.validated_data['reason']
        
        action.status = 'rejected'
        action.rejection_reason = reason[:500]
        action.save()
        
        # Audit log
        tenant = request.user.memberships.select_related('tenant').first().tenant
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='rejected',
            resource_type='action',
            resource_id=str(action.id),
            detail={'reason': reason}
        )
        
        return Response(ProposedActionSerializer(action).data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an action."""
        action = self.get_object()
        action.status = 'cancelled'
        action.save()
        
        # Audit log
        tenant = request.user.memberships.select_related('tenant').first().tenant
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='cancelled',
            resource_type='action',
            resource_id=str(action.id)
        )
        
        return Response(ProposedActionSerializer(action).data)
    
    @action(detail=True, methods=['post'])
    @transaction.atomic
    def execute(self, request, pk=None):
        """Execute an approved action."""
        from apps.payments.models import Payment
        
        # Lock the row
        action = ProposedAction.objects.select_for_update().get(pk=pk)
        tenant = request.user.memberships.select_related('tenant').first().tenant
        
        # Policy checks
        policy = PolicyEngine(tenant)
        if policy.kill_switch_active():
            raise ValidationError("Kill switch is active. Execution is blocked.")
        
        # Validation
        if action.status != 'approved' or action.approved_digest != action.payload_digest:
            raise ValidationError("No valid approval for the current action.")
        
        if action.expires_at < timezone.now():
            raise ValidationError("Approval expired. Request a fresh approval.")
        
        # High-risk actions need confirmed payment
        if action.risk_level == 'high':
            payment_id = action.payload.get('payment_id')
            if payment_id:
                payment = Payment.objects.filter(
                    tenant=tenant,
                    pk=payment_id,
                    status='confirmed'
                ).first()
                if not payment:
                    raise ValidationError(
                        "High-risk release needs a confirmed payment (tier 4 or 5 evidence)."
                    )
        
        # Queue execution task
        from apps.execution.tasks import execute_action
        execute_action.apply_async(
            args=[action.id],
            queue='execution'
        )
        
        action.status = 'executed'
        action.save()
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='executed',
            resource_type='action',
            resource_id=str(action.id),
            detail={'digest': action.payload_digest}
        )
        
        return Response(ProposedActionSerializer(action).data)


class ApprovalViewSet(mixins.ListModelMixin,
                      mixins.RetrieveModelMixin,
                      viewsets.GenericViewSet):
    """ViewSet for pending approvals (read-only)."""
    serializer_class = ProposedActionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get pending actions that haven't expired."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        return ProposedAction.objects.filter(
            tenant=tenant,
            status='pending',
            expires_at__gt=timezone.now()
        )
