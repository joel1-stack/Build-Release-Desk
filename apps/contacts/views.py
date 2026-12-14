"""Views for contacts app."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from libs.policy import PolicyEngine
from .models import Contact
from .serializers import ContactSerializer


class ContactViewSet(viewsets.ModelViewSet):
    """ViewSet for Contact model."""
    serializer_class = ContactSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter by user's tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        return Contact.objects.filter(tenant=tenant)
    
    def perform_create(self, serializer):
        """Create contact with tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save(tenant=tenant)
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='created',
            resource_type='contact',
            resource_id=str(serializer.instance.id)
        )
    
    def perform_update(self, serializer):
        """Update contact with audit."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        serializer.save()
        
        # Audit log
        from apps.audit.models import AuditLog
        AuditLog.create_log(
            tenant=tenant,
            actor=self.request.user.email,
            verb='updated',
            resource_type='contact',
            resource_id=str(serializer.instance.id)
        )
