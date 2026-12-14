"""Views for cases app."""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Case
from .serializers import CaseSerializer, CaseListSerializer


class CaseViewSet(viewsets.ModelViewSet):
    """ViewSet for Case model."""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Use list serializer for list action."""
        if self.action == 'list':
            return CaseListSerializer
        return CaseSerializer
    
    def get_queryset(self):
        """Filter by user's tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        queryset = Case.objects.filter(tenant=tenant).select_related('contact')
        
        # Filter by status if provided
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset
    
    def perform_create(self, serializer):
        """Create case with tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save(tenant=tenant)
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='created',
            resource_type='case',
            resource_id=str(serializer.instance.id)
        )
    
    def perform_update(self, serializer):
        """Update case with audit."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save()
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='updated',
            resource_type='case',
            resource_id=str(serializer.instance.id)
        )
    
    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """Close a case."""
        case = self.get_object()
        case.status = 'closed'
        case.save()
        
        # Audit log
        tenant = request.user.memberships.select_related('tenant').first().tenant
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='closed',
            resource_type='case',
            resource_id=str(case.id)
        )
        
        return Response(CaseSerializer(case).data)
    
    @action(detail=True, methods=['post'])
    def reopen(self, request, pk=None):
        """Reopen a case."""
        case = self.get_object()
        case.status = 'open'
        case.save()
        
        # Audit log
        tenant = request.user.memberships.select_related('tenant').first().tenant
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=request.user.email,
            verb='reopened',
            resource_type='case',
            resource_id=str(case.id)
        )
        
        return Response(CaseSerializer(case).data)
