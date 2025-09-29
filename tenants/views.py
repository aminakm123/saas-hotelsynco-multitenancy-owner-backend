from django.shortcuts import render
from django.contrib.auth import get_user_model
from django.db import models
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from drf_yasg.utils import swagger_auto_schema
from datetime import date, timedelta
from django.utils import timezone
from .models import Client, Domain
from .serializers import TenantSerializer, TenantCreateSerializer, AdminUserSerializer, AdminLoginSerializer, TenantLoginSerializer
import re
from django_tenants.utils import schema_context

# Import subscription models and serializers from common app
from common.models import (
    SubscriptionPlan, PlanFeature, SubscriptionPlanFeature,
    UserSubscription, SubscriptionHistory
)
from common.serializers import (
    SubscriptionPlanSerializer, SubscriptionPlanDetailSerializer,
    PlanFeatureSerializer, SubscriptionPlanFeatureSerializer, UserSubscriptionSerializer,
    SubscriptionHistorySerializer, PricingPlansSerializer,
    SubscriptionCreateSerializer, SubscriptionUpdateSerializer
)

User = get_user_model()

# Create your views here.

@api_view(['POST'])
@permission_classes([IsAdminUser])
def create_tenant(request):
    try:
        # Extract data from request
        name = request.data.get('name')
        domain_name = request.data.get('domain')  # e.g., tenant1.localhost
        trial_days = int(request.data.get('trial_days', 30))

        if not name or not domain_name:
            return Response(
                {'error': 'Both name and domain are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create the tenant
        tenant = Client(
            name=name,
            paid_until=date.today() + timedelta(days=trial_days),
            on_trial=True
        )
        tenant.save()  # This automatically creates the database schema

        # Add the domain
        domain = Domain()
        domain.domain = domain_name
        domain.tenant = tenant
        domain.is_primary = True
        domain.save()

        return Response({
            'message': 'Tenant created successfully',
            'tenant': {
                'name': tenant.name,
                'schema_name': tenant.schema_name,
                'domain': domain_name
            }
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([AllowAny])
def tenant_signup(request):
    try:
        name = request.data.get('name')
        domain_name = request.data.get('domain')
        admin_username = request.data.get('admin_username')
        admin_email = request.data.get('admin_email')
        admin_password = request.data.get('admin_password')
        trial_days = int(request.data.get('trial_days', 30))

        # If admin_username is not provided, use email as username
        if not admin_username:
            admin_username = admin_email

        if not all([name, domain_name, admin_email, admin_password]):
            return Response({'error': 'Name, domain, admin_email, and admin_password are required.'}, status=status.HTTP_400_BAD_REQUEST)

        # Generate a valid schema name from the company name
        schema_name = re.sub(r'[^a-zA-Z0-9]', '_', name.lower()).strip('_')
        if not schema_name:
            schema_name = 'tenant'
        
        # Ensure schema name starts with a letter
        if schema_name[0].isdigit():
            schema_name = 'tenant_' + schema_name

        # Create the tenant
        tenant = Client(
            schema_name=schema_name,
            name=name,
            paid_until=date.today() + timedelta(days=trial_days),
            on_trial=True
        )
        tenant.save()  # This creates the schema

        # Add the domain
        domain = Domain()
        domain.domain = domain_name
        domain.tenant = tenant
        domain.is_primary = True
        domain.save()

        # Create the admin user in the tenant's schema
        with schema_context(tenant.schema_name):
            admin_user = User.objects.create_user(
                username=admin_username,
                email=admin_email,
                password=admin_password,
                is_staff=True,
                is_superuser=False,
                role='tenant_admin'
            )

        return Response({
            'message': 'Tenant and admin user created successfully. Please log in at your domain.',
            'tenant': {
                'name': tenant.name,
                'schema_name': tenant.schema_name,
                'domain': domain_name,
                'admin_username': admin_username
            }
        }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class TenantPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

@api_view(['GET'])
@permission_classes([IsAdminUser])
def list_tenants(request):
    """
    List all tenants with pagination and filtering options.
    
    Query parameters:
    - page: Page number
    - page_size: Number of items per page (max 100)
    - search: Search by tenant name or domain
    - trial_only: Show only trial tenants (true/false)
    - expired_only: Show only expired tenants (true/false)
    - active_only: Show only active tenants (true/false)
    """
    try:
        queryset = Client.objects.all().prefetch_related('domains').order_by('-created_on')
        
        # Search filter
        search = request.GET.get('search')
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(domains__domain__icontains=search)
            ).distinct()
        
        # Trial filter
        trial_only = request.GET.get('trial_only')
        if trial_only and trial_only.lower() == 'true':
            queryset = queryset.filter(on_trial=True)
        
        # Expired filter
        expired_only = request.GET.get('expired_only')
        if expired_only and expired_only.lower() == 'true':
            queryset = queryset.filter(paid_until__lt=date.today())
        
        # Active filter
        active_only = request.GET.get('active_only')
        if active_only and active_only.lower() == 'true':
            queryset = queryset.filter(paid_until__gte=date.today())
        
        # Pagination
        paginator = TenantPagination()
        page = paginator.paginate_queryset(queryset, request)
        
        if page is not None:
            serializer = TenantSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        # If no pagination is needed
        serializer = TenantSerializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAdminUser])
def tenant_stats(request):
    """
    Get tenant statistics summary.
    """
    try:
        from django.db.models import Count, Q
        
        total_tenants = Client.objects.count()
        trial_tenants = Client.objects.filter(on_trial=True).count()
        paid_tenants = Client.objects.filter(on_trial=False).count()
        active_tenants = Client.objects.filter(paid_until__gte=date.today()).count()
        expired_tenants = Client.objects.filter(paid_until__lt=date.today()).count()
        
        # Recent signups (last 30 days)
        thirty_days_ago = date.today() - timedelta(days=30)
        recent_signups = Client.objects.filter(created_on__gte=thirty_days_ago).count()
        
        return Response({
            'total_tenants': total_tenants,
            'trial_tenants': trial_tenants,
            'paid_tenants': paid_tenants,
            'active_tenants': active_tenants,
            'expired_tenants': expired_tenants,
            'recent_signups': recent_signups,
            'stats_date': date.today()
        })
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


class AdminSignupAPI(ModelViewSet):
    """
    View to handle admin signup.
    """

    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer

    @swagger_auto_schema(
        request_body=AdminUserSerializer, operation_description="Admin SignUp"
    )
    def post(self, request):
        serializer = AdminUserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Admin user created successfully."},
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============================================================================
# SUBSCRIPTION AND PRICING API VIEWS
# ============================================================================

class SubscriptionPlanViewSet(viewsets.ModelViewSet):
    """ViewSet for subscription plans - full CRUD operations for admins, read-only for users"""
    queryset = SubscriptionPlan.objects.all()
    serializer_class = SubscriptionPlanSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return SubscriptionPlan.objects.all()
        return SubscriptionPlan.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return SubscriptionPlanDetailSerializer
        return SubscriptionPlanSerializer
    
    @action(detail=False, methods=['get'])
    def pricing(self, request):
        """Get all active plans and features for pricing page"""
        plans = SubscriptionPlan.objects.filter(is_active=True).prefetch_related('plan_features__feature')
        features = PlanFeature.objects.filter(is_active=True)
        
        data = {
            'plans': plans,
            'features': features
        }
        
        serializer = PricingPlansSerializer(data)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def features(self, request, pk=None):
        """Get all features for a specific plan"""
        plan = self.get_object()
        features = plan.plan_features.filter(feature__is_active=True)
        serializer = SubscriptionPlanDetailSerializer(plan)
        return Response(serializer.data)


class UserSubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user subscriptions"""
    serializer_class = UserSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return UserSubscription.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SubscriptionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SubscriptionUpdateSerializer
        return UserSubscriptionSerializer
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a subscription"""
        subscription = self.get_object()
        
        if subscription.status == 'canceled':
            return Response(
                {'error': 'Subscription is already canceled.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'canceled'
        subscription.canceled_at = timezone.now()
        subscription.auto_renew = False
        subscription.save()
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=request.user,
            subscription=subscription,
            action='canceled',
            old_plan=subscription.plan,
            notes='Subscription canceled by user'
        )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reactivate(self, request, pk=None):
        """Reactivate a canceled subscription"""
        subscription = self.get_object()
        
        if subscription.status != 'canceled':
            return Response(
                {'error': 'Can only reactivate canceled subscriptions.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if still within grace period (e.g., 7 days after cancellation)
        if subscription.canceled_at and \
           timezone.now() > subscription.canceled_at + timedelta(days=7):
            return Response(
                {'error': 'Grace period for reactivation has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'active'
        subscription.canceled_at = None
        subscription.auto_renew = True
        subscription.save()
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=request.user,
            subscription=subscription,
            action='reactivated',
            new_plan=subscription.plan,
            notes='Subscription reactivated by user'
        )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def upgrade(self, request, pk=None):
        """Upgrade subscription to a different plan"""
        subscription = self.get_object()
        new_plan_id = request.data.get('plan_id')
        
        if not new_plan_id:
            return Response(
                {'error': 'plan_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            new_plan = SubscriptionPlan.objects.get(id=new_plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response(
                {'error': 'Invalid subscription plan.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if subscription.plan.id == new_plan.id:
            return Response(
                {'error': 'User is already on this plan.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        old_plan = subscription.plan
        
        # Calculate new end date based on new plan
        if subscription.billing_interval == 'yearly':
            subscription.end_date = timezone.now() + timedelta(days=365)
        else:
            subscription.end_date = timezone.now() + timedelta(days=30)
        
        subscription.plan = new_plan
        subscription.amount_paid = new_plan.get_price(subscription.billing_interval)
        subscription.save()
        
        # Determine if upgrade or downgrade
        action = 'upgraded' if new_plan.price_monthly > old_plan.price_monthly else 'downgraded'
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=request.user,
            subscription=subscription,
            action=action,
            old_plan=old_plan,
            new_plan=new_plan,
            amount=subscription.amount_paid,
            notes=f'Plan {action} from {old_plan.name} to {new_plan.name}'
        )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current user's subscription"""
        try:
            subscription = UserSubscription.objects.get(user=request.user)
            serializer = UserSubscriptionSerializer(subscription)
            return Response(serializer.data)
        except UserSubscription.DoesNotExist:
            return Response(
                {'message': 'No active subscription found.'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get subscription history for current user"""
        history = SubscriptionHistory.objects.filter(user=request.user)
        serializer = SubscriptionHistorySerializer(history, many=True)
        return Response(serializer.data)


class PlanFeatureViewSet(viewsets.ModelViewSet):
    """ViewSet for plan features - full CRUD operations for admins, read-only for users"""
    queryset = PlanFeature.objects.all()
    serializer_class = PlanFeatureSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return PlanFeature.objects.all()
        return PlanFeature.objects.filter(is_active=True)


class SubscriptionPlanFeatureViewSet(viewsets.ModelViewSet):
    """ViewSet for managing plan-feature relationships"""
    queryset = SubscriptionPlanFeature.objects.all()
    serializer_class = SubscriptionPlanFeatureSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        plan_id = self.request.query_params.get('plan_id')
        if plan_id:
            return SubscriptionPlanFeature.objects.filter(plan_id=plan_id)
        return SubscriptionPlanFeature.objects.all()


# ============================================================================
# ADDITIONAL SUBSCRIPTION API ENDPOINTS
# ============================================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def subscription_status(request):
    """Check subscription status for a user (can be used by frontend)"""
    if not request.user.is_authenticated:
        return Response({'status': 'unauthenticated'})
    
    try:
        subscription = UserSubscription.objects.get(user=request.user)
        serializer = UserSubscriptionSerializer(subscription)
        return Response({
            'has_subscription': True,
            'subscription': serializer.data
        })
    except UserSubscription.DoesNotExist:
        return Response({
            'has_subscription': False,
            'message': 'No subscription found'
        })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def check_feature_access(request):
    """Check if user has access to a specific feature"""
    feature_key = request.data.get('feature_key')
    
    if not feature_key:
        return Response(
            {'error': 'feature_key is required.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        subscription = UserSubscription.objects.get(user=request.user)
        if not subscription.is_active():
            return Response({
                'has_access': False,
                'reason': 'No active subscription'
            })
        
        feature_value = subscription.get_feature_value(feature_key)
        
        return Response({
            'has_access': feature_value is not None,
            'value': feature_value,
            'plan': subscription.plan.name
        })
        
    except UserSubscription.DoesNotExist:
        return Response({
            'has_access': False,
            'reason': 'No subscription found'
        })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_pricing_plans(request):
    """Get all pricing plans with features for display"""
    try:
        plans = SubscriptionPlan.objects.filter(is_active=True).prefetch_related('plan_features__feature')
        features = PlanFeature.objects.filter(is_active=True)
        
        data = {
            'plans': plans,
            'features': features
        }
        
        serializer = PricingPlansSerializer(data)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def compare_plans(request):
    """Compare different subscription plans side by side"""
    try:
        plans = SubscriptionPlan.objects.filter(is_active=True).prefetch_related('plan_features__feature')
        
        comparison_data = []
        for plan in plans:
            plan_data = {
                'plan': SubscriptionPlanSerializer(plan).data,
                'features': []
            }
            
            for plan_feature in plan.plan_features.filter(feature__is_active=True):
                feature_data = {
                    'feature': PlanFeatureSerializer(plan_feature.feature).data,
                    'value': plan_feature.get_value(),
                    'included': plan_feature.is_included
                }
                plan_data['features'].append(feature_data)
            
            comparison_data.append(plan_data)
        
        return Response({
            'plans': comparison_data,
            'total_plans': len(comparison_data)
        })
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def upgrade_subscription(request):
    """Upgrade user's subscription to a different plan"""
    try:
        new_plan_id = request.data.get('plan_id')
        billing_interval = request.data.get('billing_interval', 'monthly')
        
        if not new_plan_id:
            return Response(
                {'error': 'plan_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            new_plan = SubscriptionPlan.objects.get(id=new_plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response(
                {'error': 'Invalid subscription plan.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get or create user subscription
        subscription, created = UserSubscription.objects.get_or_create(
            user=request.user,
            defaults={
                'plan': new_plan,
                'status': 'active',
                'billing_interval': billing_interval,
                'end_date': timezone.now() + timedelta(days=365 if billing_interval == 'yearly' else 30),
                'amount_paid': new_plan.get_price(billing_interval),
                'auto_renew': True
            }
        )
        
        if not created:
            # Update existing subscription
            old_plan = subscription.plan
            subscription.plan = new_plan
            subscription.billing_interval = billing_interval
            subscription.end_date = timezone.now() + timedelta(days=365 if billing_interval == 'yearly' else 30)
            subscription.amount_paid = new_plan.get_price(billing_interval)
            subscription.save()
            
            # Create history record
            action = 'upgraded' if new_plan.price_monthly > old_plan.price_monthly else 'downgraded'
            SubscriptionHistory.objects.create(
                user=request.user,
                subscription=subscription,
                action=action,
                old_plan=old_plan,
                new_plan=new_plan,
                amount=subscription.amount_paid,
                notes=f'Plan {action} from {old_plan.name} to {new_plan.name}'
            )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def cancel_subscription(request):
    """Cancel user's subscription"""
    try:
        subscription = UserSubscription.objects.get(user=request.user)
        
        if subscription.status == 'canceled':
            return Response(
                {'error': 'Subscription is already canceled.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'canceled'
        subscription.canceled_at = timezone.now()
        subscription.auto_renew = False
        subscription.save()
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=request.user,
            subscription=subscription,
            action='canceled',
            old_plan=subscription.plan,
            notes='Subscription canceled by user'
        )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data)
        
    except UserSubscription.DoesNotExist:
        return Response(
            {'error': 'No subscription found for this user.'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def reactivate_subscription(request):
    """Reactivate a canceled subscription"""
    try:
        subscription = UserSubscription.objects.get(user=request.user)
        
        if subscription.status != 'canceled':
            return Response(
                {'error': 'Can only reactivate canceled subscriptions.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if still within grace period (e.g., 7 days after cancellation)
        if subscription.canceled_at and \
           timezone.now() > subscription.canceled_at + timedelta(days=7):
            return Response(
                {'error': 'Grace period for reactivation has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subscription.status = 'active'
        subscription.canceled_at = None
        subscription.auto_renew = True
        subscription.save()
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=request.user,
            subscription=subscription,
                action='reactivated',
                new_plan=subscription.plan,
                notes='Subscription reactivated by user'
            )
        
        serializer = UserSubscriptionSerializer(subscription)
        return Response(serializer.data)
        
    except UserSubscription.DoesNotExist:
        return Response(
            {'error': 'No subscription found for this user.'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_subscription_history(request):
    """Get subscription history for the current user"""
    try:
        history = SubscriptionHistory.objects.filter(user=request.user).order_by('-created_at')
        serializer = SubscriptionHistorySerializer(history, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# FEATURE MANAGEMENT API ENDPOINTS
# ============================================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def list_features(request):
    """List all available features"""
    try:
        features = PlanFeature.objects.filter(is_active=True)
        serializer = PlanFeatureSerializer(features, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def get_feature_details(request, feature_key):
    """Get details of a specific feature"""
    try:
        feature = PlanFeature.objects.get(feature_key=feature_key, is_active=True)
        serializer = PlanFeatureSerializer(feature)
        return Response(serializer.data)
    except PlanFeature.DoesNotExist:
        return Response(
            {'error': 'Feature not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# PLAN MANAGEMENT API ENDPOINTS
# ============================================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def list_plans(request):
    """List all available subscription plans"""
    try:
        plans = SubscriptionPlan.objects.filter(is_active=True)
        serializer = SubscriptionPlanSerializer(plans, many=True)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def get_plan_details(request, plan_id):
    """Get details of a specific subscription plan"""
    try:
        plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        serializer = SubscriptionPlanDetailSerializer(plan)
        return Response(serializer.data)
    except SubscriptionPlan.DoesNotExist:
        return Response(
            {'error': 'Plan not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def get_plan_features(request, plan_id):
    """Get all features for a specific plan"""
    try:
        plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        features = plan.plan_features.filter(feature__is_active=True)
        
        feature_data = []
        for plan_feature in features:
            feature_data.append({
                'feature': PlanFeatureSerializer(plan_feature.feature).data,
                'value': plan_feature.get_value(),
                'included': plan_feature.is_included
            })
        
        return Response({
            'plan': SubscriptionPlanSerializer(plan).data,
            'features': feature_data
        })
    except SubscriptionPlan.DoesNotExist:
        return Response(
            {'error': 'Plan not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# ADMIN MANAGEMENT API ENDPOINTS
# ============================================================================

@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def create_subscription_plan(request):
    """Create a new subscription plan"""
    try:
        serializer = SubscriptionPlanSerializer(data=request.data)
        if serializer.is_valid():
            plan = serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def create_plan_feature(request):
    """Create a new plan feature"""
    try:
        serializer = PlanFeatureSerializer(data=request.data)
        if serializer.is_valid():
            feature = serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def assign_feature_to_plan(request):
    """Assign a feature to a plan with specific values"""
    try:
        plan_id = request.data.get('plan_id')
        feature_id = request.data.get('feature_id')
        value_int = request.data.get('value_int')
        value_bool = request.data.get('value_bool')
        value_text = request.data.get('value_text')
        is_included = request.data.get('is_included', True)
        
        if not plan_id or not feature_id:
            return Response(
                {'error': 'plan_id and feature_id are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            plan = SubscriptionPlan.objects.get(id=plan_id)
            feature = PlanFeature.objects.get(id=feature_id)
        except (SubscriptionPlan.DoesNotExist, PlanFeature.DoesNotExist):
            return Response(
                {'error': 'Plan or feature not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create or update plan-feature relationship
        plan_feature, created = SubscriptionPlanFeature.objects.update_or_create(
            plan=plan,
            feature=feature,
            defaults={
                'value_int': value_int,
                'value_bool': value_bool,
                'value_text': value_text,
                'is_included': is_included
            }
        )
        
        serializer = SubscriptionPlanFeatureSerializer(plan_feature)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def bulk_create_plans(request):
    """Bulk create multiple subscription plans"""
    try:
        plans_data = request.data.get('plans', [])
        if not plans_data:
            return Response(
                {'error': 'plans array is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_plans = []
        for plan_data in plans_data:
            serializer = SubscriptionPlanSerializer(data=plan_data)
            if serializer.is_valid():
                plan = serializer.save()
                created_plans.append(serializer.data)
            else:
                return Response(
                    {'error': f'Invalid plan data: {serializer.errors}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response({
            'message': f'Successfully created {len(created_plans)} plans',
            'plans': created_plans
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def bulk_create_features(request):
    """Bulk create multiple plan features"""
    try:
        features_data = request.data.get('features', [])
        if not features_data:
            return Response(
                {'error': 'features array is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_features = []
        for feature_data in features_data:
            serializer = PlanFeatureSerializer(data=feature_data)
            if serializer.is_valid():
                feature = serializer.save()
                created_features.append(serializer.data)
            else:
                return Response(
                    {'error': f'Invalid feature data: {serializer.errors}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response({
            'message': f'Successfully created {len(created_features)} features',
            'features': created_features
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def setup_default_subscription_system(request):
    """Setup default subscription plans and features (alternative to management command)"""
    try:
        # Create default features
        default_features = [
            {
                'name': 'Maximum Rooms',
                'feature_key': 'max_rooms',
                'description': 'Number of rooms you can manage',
                'feature_type': 'limit'
            },
            {
                'name': 'Manager Dashboard',
                'feature_key': 'manager_dashboard',
                'description': 'Access to manager dashboard',
                'feature_type': 'boolean'
            },
            {
                'name': 'Owner Dashboard',
                'feature_key': 'owner_dashboard',
                'description': 'Access to owner dashboard with analytics',
                'feature_type': 'boolean'
            },
            {
                'name': 'Staff Dashboard',
                'feature_key': 'staff_dashboard',
                'description': 'Access to staff management dashboard',
                'feature_type': 'boolean'
            },
            {
                'name': 'Email Support',
                'feature_key': 'email_support',
                'description': 'Email customer support',
                'feature_type': 'boolean'
            },
            {
                'name': 'Priority Support',
                'feature_key': 'priority_support',
                'description': 'Priority customer support',
                'feature_type': 'boolean'
            },
            {
                'name': 'Dedicated Account Manager',
                'feature_key': 'dedicated_account_manager',
                'description': 'Dedicated account manager',
                'feature_type': 'boolean'
            },
            {
                'name': 'Room Status Tracking',
                'feature_key': 'room_status_tracking',
                'description': 'Real-time room status updates',
                'feature_type': 'boolean'
            },
            {
                'name': 'Basic Staff Management',
                'feature_key': 'basic_staff_management',
                'description': 'Basic staff management features',
                'feature_type': 'boolean'
            },
            {
                'name': 'Advanced Staff Management',
                'feature_key': 'advanced_staff_management',
                'description': 'Advanced staff management with scheduling',
                'feature_type': 'boolean'
            },
            {
                'name': 'Basic Reporting',
                'feature_key': 'basic_reporting',
                'description': 'Basic reporting and analytics',
                'feature_type': 'boolean'
            },
            {
                'name': 'Finance Reporting',
                'feature_key': 'finance_reporting',
                'description': 'Financial reporting and analytics',
                'feature_type': 'boolean'
            },
            {
                'name': 'Real-time Notifications',
                'feature_key': 'realtime_notifications',
                'description': 'Real-time push notifications',
                'feature_type': 'boolean'
            },
            {
                'name': 'SLA Guaranteed',
                'feature_key': 'sla_guaranteed',
                'description': 'Service level agreement guarantee',
                'feature_type': 'boolean'
            },
            {
                'name': 'Multi-property Management',
                'feature_key': 'multi_property_management',
                'description': 'Manage multiple properties',
                'feature_type': 'boolean'
            },
            {
                'name': 'White-label Options',
                'feature_key': 'white_label_options',
                'description': 'White-label customization options',
                'feature_type': 'boolean'
            },
            {
                'name': 'Advanced Security Features',
                'feature_key': 'advanced_security_features',
                'description': 'Enhanced security and compliance features',
                'feature_type': 'boolean'
            },
            {
                'name': 'Maximum Properties',
                'feature_key': 'max_properties',
                'description': 'Number of properties you can manage',
                'feature_type': 'limit'
            }
        ]
        
        # Create features
        features = {}
        for feature_data in default_features:
            feature, created = PlanFeature.objects.get_or_create(
                feature_key=feature_data['feature_key'],
                defaults=feature_data
            )
            features[feature_data['feature_key']] = feature
        
        # Create default plans
        default_plans = [
            {
                'name': 'Starter',
                'plan_type': 'starter',
                'description': 'Perfect for small hotels',
                'price_monthly': '1899.00',
                'price_yearly': '18990.00',
                'max_rooms': 30,
                'max_properties': 1,
                'is_active': True,
                'is_popular': False
            },
            {
                'name': 'Professional',
                'plan_type': 'professional',
                'description': 'Most popular for growing hotels',
                'price_monthly': '4000.00',
                'price_yearly': '38400.00',
                'max_rooms': 80,
                'max_properties': 1,
                'is_active': True,
                'is_popular': True
            },
            {
                'name': 'Enterprise',
                'plan_type': 'enterprise',
                'description': 'For hotel chains and large properties',
                'price_monthly': '9999.00',
                'price_yearly': '99990.00',
                'max_rooms': 999,
                'max_properties': 10,
                'is_active': True,
                'is_popular': False
            }
        ]
        
        created_plans = []
        for plan_data in default_plans:
            plan, created = SubscriptionPlan.objects.get_or_create(
                plan_type=plan_data['plan_type'],
                defaults=plan_data
            )
            created_plans.append(plan)
        
        # Assign features to plans
        plan_features = {
            'starter': {
                'max_rooms': {'value_int': 30, 'is_included': True},
                'max_properties': {'value_int': 1, 'is_included': True},
                'manager_dashboard': {'value_bool': True, 'is_included': True},
                'email_support': {'value_bool': True, 'is_included': True},
                'room_status_tracking': {'value_bool': True, 'is_included': True},
                'basic_staff_management': {'value_bool': True, 'is_included': True},
                'basic_reporting': {'value_bool': True, 'is_included': True},
                'owner_dashboard': {'value_bool': False, 'is_included': False},
                'staff_dashboard': {'value_bool': False, 'is_included': False},
                'priority_support': {'value_bool': False, 'is_included': False},
                'realtime_notifications': {'value_bool': False, 'is_included': False},
                'advanced_staff_management': {'value_bool': False, 'is_included': False},
                'finance_reporting': {'value_bool': False, 'is_included': False},
                'sla_guaranteed': {'value_bool': False, 'is_included': False},
                'multi_property_management': {'value_bool': False, 'is_included': False},
                'dedicated_account_manager': {'value_bool': False, 'is_included': False},
                'white_label_options': {'value_bool': False, 'is_included': False},
                'advanced_security_features': {'value_bool': False, 'is_included': False}
            },
            'professional': {
                'max_rooms': {'value_int': 80, 'is_included': True},
                'max_properties': {'value_int': 1, 'is_included': True},
                'manager_dashboard': {'value_bool': True, 'is_included': True},
                'owner_dashboard': {'value_bool': True, 'is_included': True},
                'priority_support': {'value_bool': True, 'is_included': True},
                'room_status_tracking': {'value_bool': True, 'is_included': True},
                'realtime_notifications': {'value_bool': True, 'is_included': True},
                'advanced_staff_management': {'value_bool': True, 'is_included': True},
                'finance_reporting': {'value_bool': True, 'is_included': True},
                'sla_guaranteed': {'value_bool': True, 'is_included': True},
                'basic_staff_management': {'value_bool': True, 'is_included': True},
                'basic_reporting': {'value_bool': True, 'is_included': True},
                'email_support': {'value_bool': True, 'is_included': True},
                'staff_dashboard': {'value_bool': False, 'is_included': False},
                'multi_property_management': {'value_bool': False, 'is_included': False},
                'dedicated_account_manager': {'value_bool': False, 'is_included': False},
                'white_label_options': {'value_bool': False, 'is_included': False},
                'advanced_security_features': {'value_bool': False, 'is_included': False}
            },
            'enterprise': {
                'max_rooms': {'value_int': 999, 'is_included': True},
                'max_properties': {'value_int': 10, 'is_included': True},
                'manager_dashboard': {'value_bool': True, 'is_included': True},
                'owner_dashboard': {'value_bool': True, 'is_included': True},
                'staff_dashboard': {'value_bool': True, 'is_included': True},
                'dedicated_account_manager': {'value_bool': True, 'is_included': True},
                'multi_property_management': {'value_bool': True, 'is_included': True},
                'white_label_options': {'value_bool': True, 'is_included': True},
                'advanced_security_features': {'value_bool': True, 'is_included': True},
                'priority_support': {'value_bool': True, 'is_included': True},
                'room_status_tracking': {'value_bool': True, 'is_included': True},
                'realtime_notifications': {'value_bool': True, 'is_included': True},
                'advanced_staff_management': {'value_bool': True, 'is_included': True},
                'finance_reporting': {'value_bool': True, 'is_included': True},
                'sla_guaranteed': {'value_bool': True, 'is_included': True},
                'basic_staff_management': {'value_bool': True, 'is_included': True},
                'basic_reporting': {'value_bool': True, 'is_included': True},
                'email_support': {'value_bool': True, 'is_included': True}
            }
        }
        
        # Create plan-feature relationships
        for plan in created_plans:
            plan_type = plan.plan_type
            if plan_type in plan_features:
                for feature_key, feature_config in plan_features[plan_type].items():
                    if feature_key in features:
                        feature = features[feature_key]
                        SubscriptionPlanFeature.objects.update_or_create(
                            plan=plan,
                            feature=feature,
                            defaults={
                                'value_int': feature_config.get('value_int'),
                                'value_bool': feature_config.get('value_bool', False),
                                'value_text': feature_config.get('value_text', ''),
                                'is_included': feature_config.get('is_included', True)
                            }
                        )
        
        return Response({
            'message': 'Default subscription system setup completed successfully!',
            'features_created': len(features),
            'plans_created': len(created_plans),
            'plan_features_created': SubscriptionPlanFeature.objects.count()
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


class AdminLoginAPI(ModelViewSet):
    """
    View to handle admin login.
    """

    serializer_class = AdminLoginSerializer
    permission_classes = [AllowAny]  # No authentication required for login

    @swagger_auto_schema(
        request_body=AdminLoginSerializer, operation_description="Admin Login"
    )
    def post(self, request):
        serializer = AdminLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            # Generate tokens
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            return Response(
                {
                    "message": "Login successful.",
                    "user": {
                        "email": user.email,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "role": user.role,
                    },
                    "refresh": str(refresh),
                    "access": str(access_token),
                },
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============================================================================
# TENANT AUTHENTICATION API ENDPOINTS
# ============================================================================

@api_view(['POST'])
@permission_classes([AllowAny])
def tenant_login(request):
    """
    Tenant login endpoint - authenticates users within a specific tenant schema
    """
    try:
        domain = request.data.get('domain')
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not all([domain, username, password]):
            return Response({
                'error': 'domain, username, and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Find the tenant by domain
        try:
            tenant_domain = Domain.objects.get(domain=domain)
            tenant = tenant_domain.tenant
        except Domain.DoesNotExist:
            return Response({
                'error': 'Invalid domain or tenant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Check if tenant is active and not expired
        if not tenant.on_trial and tenant.paid_until < timezone.now().date():
            return Response({
                'error': 'Tenant subscription has expired'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Authenticate user within tenant schema
        with schema_context(tenant.schema_name):
            try:
                user = User.objects.get(username=username)
                if not user.check_password(password):
                    return Response({
                        'error': 'Invalid credentials'
                    }, status=status.HTTP_401_UNAUTHORIZED)
                
                # Check if user is active
                if not user.is_active:
                    return Response({
                        'error': 'User account is deactivated'
                    }, status=status.HTTP_403_FORBIDDEN)
                
                # Generate JWT tokens
                refresh = RefreshToken.for_user(user)
                access_token = refresh.access_token
                
                # Add tenant info to access token
                access_token['tenant_schema'] = tenant.schema_name
                access_token['tenant_name'] = tenant.name
                access_token['user_role'] = user.role
                
                return Response({
                    'message': 'Login successful',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'role': user.role,
                        'is_staff': user.is_staff,
                        'is_superuser': user.is_superuser
                    },
                    'tenant': {
                        'name': tenant.name,
                        'schema_name': tenant.schema_name,
                        'domain': domain,
                        'trial_status': 'Active Trial' if tenant.on_trial else 'Paid Subscription',
                        'days_remaining': max(0, (tenant.paid_until - timezone.now().date()).days)
                    },
                    'tokens': {
                        'access': str(access_token),
                        'refresh': str(refresh)
                    }
                }, status=status.HTTP_200_OK)
                
            except User.DoesNotExist:
                return Response({
                    'error': 'Invalid credentials'
                }, status=status.HTTP_401_UNAUTHORIZED)
                
    except Exception as e:
        return Response({
            'error': f'Login failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def tenant_signup_login(request):
    """
    Combined tenant signup and login endpoint
    """
    try:
        # First create the tenant
        name = request.data.get('name')
        domain_name = request.data.get('domain')
        admin_username = request.data.get('admin_username')
        admin_email = request.data.get('admin_email')
        admin_password = request.data.get('admin_password')
        trial_days = int(request.data.get('trial_days', 30))
        
        if not all([name, domain_name, admin_email, admin_password]):
            return Response({
                'error': 'name, domain, admin_email, and admin_password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if domain already exists
        if Domain.objects.filter(domain=domain_name).exists():
            return Response({
                'error': 'Domain already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create tenant
        schema_name = re.sub(r'[^a-zA-Z0-9]', '_', name.lower()).strip('_')
        if not schema_name:
            schema_name = f'tenant_{timezone.now().strftime("%Y%m%d_%H%M%S")}'
        
        tenant = Client(
            name=name,
            schema_name=schema_name,
            paid_until=timezone.now().date() + timedelta(days=trial_days),
            on_trial=True
        )
        tenant.save()
        
        # Create domain
        domain = Domain(
            domain=domain_name,
            tenant=tenant,
            is_primary=True
        )
        domain.save()
        
        # Create admin user in tenant schema
        with schema_context(tenant.schema_name):
            admin_user = User.objects.create_user(
                username=admin_username or admin_email,
                email=admin_email,
                password=admin_password,
                first_name=name,
                last_name='Admin',
                role='tenant_admin',
                is_staff=True,
                is_active=True
            )
            
            # Generate JWT tokens
            refresh = RefreshToken.for_user(admin_user)
            access_token = refresh.access_token
            
            # Add tenant info to access token
            access_token['tenant_schema'] = tenant.schema_name
            access_token['tenant_name'] = tenant.name
            access_token['user_role'] = admin_user.role
            
            return Response({
                'message': 'Tenant created and login successful',
                'user': {
                    'id': admin_user.id,
                    'username': admin_user.username,
                    'email': admin_user.email,
                    'first_name': admin_user.first_name,
                    'last_name': admin_user.last_name,
                    'role': admin_user.role,
                    'is_staff': admin_user.is_staff,
                    'is_superuser': admin_user.is_superuser
                },
                'tenant': {
                    'name': tenant.name,
                    'schema_name': tenant.schema_name,
                    'domain': domain_name,
                    'trial_status': 'Active Trial',
                    'days_remaining': trial_days
                },
                'tokens': {
                    'access': str(access_token),
                    'refresh': str(refresh)
                }
            }, status=status.HTTP_201_CREATED)
            
    except Exception as e:
        return Response({
            'error': f'Tenant creation failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def tenant_logout(request):
    """
    Tenant logout endpoint - invalidates refresh token
    """
    try:
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({
                'error': 'refresh token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Blacklist the refresh token
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({
                'message': 'Logout successful'
            }, status=status.HTTP_200_OK)
        except Exception:
            return Response({
                'error': 'Invalid refresh token'
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': f'Logout failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def tenant_refresh_token(request):
    """
    Refresh access token for tenant users
    """
    try:
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({
                'error': 'refresh token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            token = RefreshToken(refresh_token)
            access_token = token.access_token
            
            # Get user info from token
            user_id = token.payload.get('user_id')
            tenant_schema = token.payload.get('tenant_schema')
            
            if not user_id or not tenant_schema:
                return Response({
                    'error': 'Invalid token payload'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Verify user still exists in tenant schema
            with schema_context(tenant_schema):
                try:
                    user = User.objects.get(id=user_id, is_active=True)
                    
                    # Generate new access token
                    new_access_token = token.access_token
                    new_access_token['token_type'] = 'access'
                    new_access_token['exp'] = timezone.now() + timedelta(minutes=60)
                    new_access_token['tenant_schema'] = tenant_schema
                    new_access_token['tenant_name'] = token.payload.get('tenant_name')
                    new_access_token['user_role'] = token.payload.get('user_role')
                    
                    return Response({
                        'access': str(new_access_token),
                        'refresh': str(token)
                    }, status=status.HTTP_200_OK)
                    
                except User.DoesNotExist:
                    return Response({
                        'error': 'User not found or inactive'
                    }, status=status.HTTP_404_NOT_FOUND)
                    
        except Exception:
            return Response({
                'error': 'Invalid refresh token'
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': f'Token refresh failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def tenant_user_profile(request):
    """
    Get current tenant user profile
    """
    try:
        # Get tenant schema from token
        tenant_schema = request.auth.payload.get('tenant_schema')
        if not tenant_schema:
            return Response({
                'error': 'Invalid token: missing tenant information'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get user info from token
        user_id = request.auth.payload.get('user_id')
        
        with schema_context(tenant_schema):
            try:
                user = User.objects.get(id=user_id, is_active=True)
                return Response({
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'role': user.role,
                        'is_staff': user.is_staff,
                        'is_superuser': user.is_superuser,
                        'date_joined': user.date_joined,
                        'last_login': user.last_login
                    }
                }, status=status.HTTP_200_OK)
                
            except User.DoesNotExist:
                return Response({
                    'error': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)
                
    except Exception as e:
        return Response({
            'error': f'Failed to get user profile: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
