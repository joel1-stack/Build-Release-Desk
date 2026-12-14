"""Views for events app."""
from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from .models import Event
from .serializers import EventSerializer, EventListSerializer


class EventViewSet(mixins.CreateModelMixin,
                   mixins.RetrieveModelMixin,
                   mixins.ListModelMixin,
                   viewsets.GenericViewSet):
    """ViewSet for Event model (read-only + create)."""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        """Use list serializer for list action."""
        if self.action == 'list':
            return EventListSerializer
        return EventSerializer
    
    def get_queryset(self):
        """Filter by user's tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        queryset = Event.objects.filter(tenant=tenant)
        
        # Filter by status if provided
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by source if provided
        source_filter = self.request.query_params.get('source')
        if source_filter:
            queryset = queryset.filter(source=source_filter)
        
        return queryset
    
    def perform_create(self, serializer):
        """Create event with tenant."""
        tenant = self.request.user.memberships.select_related('tenant').first().tenant
        
        # Set source to 'manual' if not provided
        source = serializer.validated_data.get('source', 'manual')
        serializer.save(tenant=tenant, source=source)
