"""Views for users and authentication."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from .serializers import (RegisterSerializer, LoginSerializer, 
                          AuthResponseSerializer, UserSerializer)


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Register a new user and create workspace."""
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    
    response_data = {
        'token': token.key,
        'user': UserSerializer(user).data
    }
    
    return Response(
        AuthResponseSerializer(response_data).data,
        status=status.HTTP_201_CREATED
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """Login user and return token."""
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    user = serializer.validated_data['user']
    token, _ = Token.objects.get_or_create(user=user)
    
    response_data = {
        'token': token.key,
        'user': UserSerializer(user).data
    }
    
    return Response(AuthResponseSerializer(response_data).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """Logout user by deleting token."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    """Get current user info."""
    return Response(UserSerializer(request.user).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def overview(request):
    """Get dashboard overview statistics."""
    from django.utils import timezone
    from apps.cases.models import Case
    from apps.actions.models import ProposedAction
    from apps.payments.models import Payment
    from apps.events.models import Event
    
    tenant = request.user.memberships.select_related('tenant').first().tenant
    now = timezone.now()
    
    data = {
        'open_cases': Case.objects.filter(tenant=tenant).exclude(status='closed').count(),
        'pending_approvals': ProposedAction.objects.filter(
            tenant=tenant,
            status='pending',
            expires_at__gt=now
        ).count(),
        'ready_to_execute': ProposedAction.objects.filter(
            tenant=tenant,
            status='approved'
        ).count(),
        'payments_to_verify': Payment.objects.filter(
            tenant=tenant,
            status__in=['observed', 'pending_verification']
        ).count(),
        'confirmed_payments': Payment.objects.filter(
            tenant=tenant,
            status='confirmed'
        ).count(),
        'events_today': Event.objects.filter(
            tenant=tenant,
            created_at__date=now.date()
        ).count(),
    }
    
    return Response(data)
