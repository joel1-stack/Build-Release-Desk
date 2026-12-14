from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .models import User
from .serializers import UserSerializer


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for user management."""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return users in the same tenant as current user."""
        if not self.request.tenant:
            return User.objects.none()
        
        return User.objects.filter(
            tenant_memberships__tenant=self.request.tenant,
            is_active=True
        ).distinct()


class CurrentUserView(APIView):
    """Get current authenticated user details."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
