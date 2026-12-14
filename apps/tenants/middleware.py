"""
Tenant middleware for Release Desk.
Ensures all requests are scoped to a tenant workspace.
"""
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponseForbidden


class TenantMiddleware(MiddlewareMixin):
    """
    Middleware to set the current tenant on each request.
    
    The tenant is determined from:
    1. User's current active workspace (from session)
    2. User's default workspace (from profile)
    3. First workspace the user has access to
    """
    
    def process_request(self, request):
        """Set tenant on request object."""
        request.tenant = None
        
        if request.user.is_authenticated:
            # Get tenant from session or user's default workspace
            tenant_id = request.session.get('tenant_id')
            
            if tenant_id:
                try:
                    from apps.tenants.models import Tenant, TenantMembership
                    
                    # Verify user has access to this tenant
                    tenant = Tenant.objects.get(
                        id=tenant_id,
                        memberships__user=request.user,
                        is_active=True
                    )
                    request.tenant = tenant
                except Tenant.DoesNotExist:
                    # Invalid tenant, clear from session
                    request.session.pop('tenant_id', None)
            
            # If no tenant set, use user's default or first available
            if not request.tenant:
                from apps.tenants.models import TenantMembership
                
                membership = TenantMembership.objects.filter(
                    user=request.user,
                    tenant__is_active=True
                ).select_related('tenant').first()
                
                if membership:
                    request.tenant = membership.tenant
                    request.session['tenant_id'] = membership.tenant.id
        
        return None
