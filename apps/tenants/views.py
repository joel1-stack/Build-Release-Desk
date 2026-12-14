from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .models import Tenant, TenantMembership
from .serializers import TenantSerializer, TenantMembershipSerializer


class TenantViewSet(viewsets.ModelViewSet):
    """ViewSet for managing tenant workspaces."""
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return tenants the current user has access to."""
        return Tenant.objects.filter(
            memberships__user=self.request.user,
            is_active=True
        ).distinct()
    
    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        """Get all members of a tenant."""
        tenant = self.get_object()
        memberships = TenantMembership.objects.filter(tenant=tenant)
        serializer = TenantMembershipSerializer(memberships, many=True)
        return Response(serializer.data)


class SwitchTenantView(APIView):
    """API endpoint to switch between tenants."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        tenant_id = request.data.get('tenant_id')
        
        try:
            # Verify user has access to this tenant
            tenant = Tenant.objects.get(
                id=tenant_id,
                memberships__user=request.user,
                is_active=True
            )
            
            # Set in session
            request.session['tenant_id'] = tenant.id
            
            return Response({
                'message': 'Tenant switched successfully',
                'tenant': TenantSerializer(tenant).data
            })
        except Tenant.DoesNotExist:
            return Response(
                {'error': 'Tenant not found or access denied'},
                status=status.HTTP_404_NOT_FOUND
            )
