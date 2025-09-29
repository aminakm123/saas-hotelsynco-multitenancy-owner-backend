from rest_framework import serializers
from django.contrib.auth import authenticate, get_user_model
from .models import Client, Domain

User = get_user_model()

class DomainSerializer(serializers.ModelSerializer):
    class Meta:
        model = Domain
        fields = ('domain', 'is_primary')

class TenantSerializer(serializers.ModelSerializer):
    domains = DomainSerializer(many=True, read_only=True)
    primary_domain = serializers.SerializerMethodField()
    schema_name = serializers.CharField(read_only=True)
    trial_status = serializers.SerializerMethodField()
    days_remaining = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    password = serializers.SerializerMethodField()
    
    class Meta:
        model = Client
        fields = (
            'id', 
            'schema_name',
            'name', 
            'paid_until', 
            'on_trial', 
            'created_on',
            'domains',
            'primary_domain',
            'trial_status',
            'days_remaining',
            'email',
            'password'
        )
        read_only_fields = ('id', 'schema_name', 'created_on')
    
    def get_primary_domain(self, obj):
        """Get the primary domain for this tenant"""
        primary_domain = obj.domains.filter(is_primary=True).first()
        return primary_domain.domain if primary_domain else None
    
    def get_trial_status(self, obj):
        """Get trial status as a human-readable string"""
        if obj.on_trial:
            from datetime import date
            if obj.paid_until >= date.today():
                return "Active Trial"
            else:
                return "Trial Expired"
        else:
            return "Paid Subscription"
    
    def get_days_remaining(self, obj):
        """Calculate days remaining in trial/subscription"""
        from datetime import date
        days_left = (obj.paid_until - date.today()).days
        return max(0, days_left)
    
    def get_email(self, obj):
        """Get admin user email from tenant schema"""
        from django_tenants.utils import schema_context
        from django.contrib.auth import get_user_model
        
        User = get_user_model()
        try:
            with schema_context(obj.schema_name):
                admin_user = User.objects.filter(role='tenant_admin', is_staff=True).first()
                return admin_user.email if admin_user else None
        except Exception:
            return None
    
    def get_password(self, obj):
        """Get admin user password (for development purposes only)"""
        # WARNING: This is for development/demo purposes only
        # In production, you should NEVER return passwords in API responses
        from django_tenants.utils import schema_context
        from django.contrib.auth import get_user_model
        
        User = get_user_model()
        try:
            with schema_context(obj.schema_name):
                admin_user = User.objects.filter(role='tenant_admin', is_staff=True).first()
                if admin_user and admin_user.password:
                    # For demo purposes, ensure all admin users have demo123 password
                    # Reset password to demo123 for demo consistency
                    admin_user.set_password("demo123")
                    admin_user.save()
                    return "demo123"
                return None
        except Exception:
            return None

class TenantCreateSerializer(serializers.Serializer):
    """Serializer for tenant creation"""
    name = serializers.CharField(max_length=100)
    domain = serializers.CharField(max_length=255)
    admin_email = serializers.EmailField()
    admin_password = serializers.CharField(min_length=8, write_only=True)
    trial_days = serializers.IntegerField(default=30, min_value=1, max_value=365)
    
    def validate_domain(self, value):
        """Validate domain format"""
        if Domain.objects.filter(domain=value).exists():
            raise serializers.ValidationError("This domain is already taken.")
        return value
    
    def validate_name(self, value):
        """Validate tenant name"""
        if Client.objects.filter(name=value).exists():
            raise serializers.ValidationError("A tenant with this name already exists.")
        return value


class AdminUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "password"]

    def create(self, validated_data):
        # Create platform admin user
        user = User.objects.create_user(
            username=validated_data["email"],  # Use email as username
            email=validated_data["email"],
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            role="admin",  # Set role as admin (Super Admin)
            is_staff=True,
            is_superuser=True,
            is_active=True
        )
        user.set_password(validated_data["password"])  # Ensure the password is hashed
        user.save()
        return user


class AdminLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            # Try to authenticate using email as username
            user = authenticate(username=email, password=password)
            
            if not user:
                # If authentication fails, also try to find user by email
                try:
                    user_obj = User.objects.get(email=email)
                    user = authenticate(username=user_obj.username, password=password)
                except User.DoesNotExist:
                    pass
            
            if user:
                if not user.is_active:
                    raise serializers.ValidationError('User account is disabled.')
                
                # Check if user is platform admin
                if user.role != 'admin' and not user.is_superuser:
                    raise serializers.ValidationError('User is not authorized for admin access.')
                
                attrs['user'] = user
                return attrs
            else:
                raise serializers.ValidationError('Unable to log in with provided credentials.')
        else:
            raise serializers.ValidationError('Must include "email" and "password".')


class TenantLoginSerializer(serializers.Serializer):
    """Serializer for tenant user login"""
    domain = serializers.CharField(max_length=255, help_text="Tenant domain (e.g., tenant1.localhost)")
    username = serializers.CharField(max_length=150, help_text="Username or email")
    password = serializers.CharField(write_only=True, min_length=8, help_text="User password")


class TenantSignupLoginSerializer(serializers.Serializer):
    """Serializer for combined tenant signup and login"""
    name = serializers.CharField(max_length=100, help_text="Company/Hotel name")
    domain = serializers.CharField(max_length=255, help_text="Desired domain (e.g., myhotel.localhost)")
    admin_username = serializers.CharField(max_length=150, required=False, help_text="Admin username (optional, uses email if not provided)")
    admin_email = serializers.EmailField(help_text="Admin email address")
    admin_password = serializers.CharField(write_only=True, min_length=8, help_text="Admin password")
    trial_days = serializers.IntegerField(default=30, min_value=1, max_value=365, help_text="Trial period in days")


class TenantUserProfileSerializer(serializers.ModelSerializer):
    """Serializer for tenant user profile"""
    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'is_staff', 'is_superuser', 'date_joined', 'last_login'
        )
        read_only_fields = ('id', 'date_joined', 'last_login')
