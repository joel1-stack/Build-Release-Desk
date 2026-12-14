"""Serializers for users app."""
from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework.authtoken.models import Token

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    workspace = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'is_active', 
                  'date_joined', 'workspace']
        read_only_fields = ['id', 'email', 'date_joined']
    
    def get_workspace(self, obj):
        """Get the user's primary workspace."""
        membership = obj.memberships.select_related('tenant').first()
        if membership:
            return {
                'id': membership.tenant.id,
                'name': membership.tenant.name,
                'role': membership.role
            }
        return None


class RegisterSerializer(serializers.Serializer):
    """Serializer for user registration."""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, min_length=8, write_only=True)
    name = serializers.CharField(required=False, allow_blank=True)
    workspace = serializers.CharField(required=False, allow_blank=True)
    
    def validate_email(self, value):
        """Check that email is not already in use."""
        email = value.lower().strip()
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email
    
    def create(self, validated_data):
        """Create user and workspace."""
        from apps.tenants.models import Tenant, TenantMembership
        from django.db import transaction
        
        email = validated_data['email'].lower().strip()
        password = validated_data['password']
        name = validated_data.get('name', '').strip()
        workspace_name = validated_data.get('workspace', '').strip()
        
        with transaction.atomic():
            # Create user
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=name
            )
            
            # Create workspace
            if not workspace_name:
                workspace_name = f"{name or email}'s workspace"
            tenant = Tenant.objects.create(name=workspace_name)
            
            # Create membership
            TenantMembership.objects.create(
                user=user,
                tenant=tenant,
                role='owner'
            )
            
            return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, data):
        """Authenticate user."""
        from django.contrib.auth import authenticate
        
        email = data['email'].lower().strip()
        password = data['password']
        
        user = authenticate(username=email, password=password)
        if not user:
            raise serializers.ValidationError("Email or password is incorrect.")
        
        data['user'] = user
        return data


class AuthResponseSerializer(serializers.Serializer):
    """Serializer for auth response."""
    token = serializers.CharField()
    user = UserSerializer()
