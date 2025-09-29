from django.shortcuts import render
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta
from .models import (
    User, Product, Order, OrderItem,
    SubscriptionPlan, PlanFeature, SubscriptionPlanFeature,
    UserSubscription, SubscriptionHistory
)
from tenants.models import Client
from .serializers import (
    UserSerializer, ProductSerializer, OrderSerializer, OrderItemSerializer,
    SubscriptionPlanSerializer, SubscriptionPlanDetailSerializer,
    PlanFeatureSerializer, UserSubscriptionSerializer,
    SubscriptionHistorySerializer, PricingPlansSerializer,
    SubscriptionCreateSerializer, SubscriptionUpdateSerializer
)
from .permissions import IsSuperAdmin, IsTenantAdmin, IsRegularUser
from rest_framework.permissions import AllowAny

# Create your views here.

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsTenantAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return User.objects.all()
        elif user.is_tenant_admin():
            return User.objects.filter(is_superuser=False)
        return User.objects.filter(id=user.id)

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsTenantAdmin()]
        return [permissions.IsAuthenticated()]

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.action in ['update_status']:
            return [IsTenantAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_tenant_admin():
            return Order.objects.all()
        return Order.objects.filter(user=user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        items_data = request.data.pop('items', [])
        total_amount = 0

        # Calculate total amount and validate stock
        for item in items_data:
            product = Product.objects.get(id=item['product'])
            if product.stock < item['quantity']:
                return Response({'error': f'Insufficient stock for {product.name}'}, status=400)
            total_amount += product.price * item['quantity']

        # Create order
        order_data = {
            'user': request.user.id,
            'total_amount': total_amount,
            'status': 'pending'
        }
        order_serializer = self.get_serializer(data=order_data)
        order_serializer.is_valid(raise_exception=True)
        order = order_serializer.save()

        # Create order items and update stock
        for item in items_data:
            product = Product.objects.get(id=item['product'])
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item['quantity'],
                price=product.price
            )
            product.stock -= item['quantity']
            product.save()

        return Response(order_serializer.data, status=201)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        order = self.get_object()
        status = request.data.get('status')
        if status not in [choice[0] for choice in Order.STATUS_CHOICES]:
            return Response({'error': 'Invalid status'}, status=400)
        order.status = status
        order.save()
        return Response(self.get_serializer(order).data)

class DashboardViewSet(viewsets.ViewSet):
    def get_permissions(self):
        if self.action == 'admin_stats':
            return [IsSuperAdmin()]
        elif self.action == 'tenant_stats':
            return [IsTenantAdmin()]
        return [permissions.IsAuthenticated()]

    @action(detail=False, methods=['get'])
    def admin_stats(self, request):
        """Super admin dashboard statistics"""
        total_tenants = Client.objects.count()
        total_users = User.objects.count()
        tenants_data = Client.objects.annotate(
            user_count=Count('users'),
            order_count=Count('orders'),
            revenue=Sum('orders__total_amount')
        ).values('name', 'user_count', 'order_count', 'revenue')

        return Response({
            'total_tenants': total_tenants,
            'total_users': total_users,
            'tenants_data': tenants_data
        })

    @action(detail=False, methods=['get'])
    def tenant_stats(self, request):
        """Tenant admin dashboard statistics"""
        total_users = User.objects.filter(is_superuser=False).count()
        total_products = Product.objects.count()
        total_orders = Order.objects.count()
        revenue = Order.objects.filter(status='completed').aggregate(
            total=Sum('total_amount')
        )['total'] or 0

        recent_orders = OrderSerializer(
            Order.objects.order_by('-created_at')[:5],
            many=True
        ).data

        low_stock_products = ProductSerializer(
            Product.objects.filter(stock__lt=10),
            many=True
        ).data

        return Response({
            'total_users': total_users,
            'total_products': total_products,
            'total_orders': total_orders,
            'revenue': revenue,
            'recent_orders': recent_orders,
            'low_stock_products': low_stock_products
        })

    @action(detail=False, methods=['get'])
    def user_stats(self, request):
        """Regular user dashboard statistics"""
        user = request.user
        total_orders = Order.objects.filter(user=user).count()
        total_spent = Order.objects.filter(
            user=user,
            status='completed'
        ).aggregate(total=Sum('total_amount'))['total'] or 0

        recent_orders = OrderSerializer(
            Order.objects.filter(user=user).order_by('-created_at')[:5],
            many=True
        ).data

        return Response({
            'total_orders': total_orders,
            'total_spent': total_spent,
            'recent_orders': recent_orders
        })

@api_view(['POST'])
@permission_classes([AllowAny])
def user_signup(request):
    from .models import User
    data = request.data
    required_fields = ['username', 'email', 'password']
    if not all(field in data and data[field] for field in required_fields):
        return Response({'error': 'username, email, and password are required.'}, status=400)
    if User.objects.filter(username=data['username']).exists():
        return Response({'error': 'Username already exists.'}, status=400)
    if User.objects.filter(email=data['email']).exists():
        return Response({'error': 'Email already exists.'}, status=400)
    user = User.objects.create_user(
        username=data['username'],
        email=data['email'],
        password=data['password'],
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', ''),
        phone=data.get('phone', ''),
        address=data.get('address', ''),
        role='user'
    )
    return Response({'message': 'User created successfully. Please log in.'}, status=201)


class SubscriptionPlanViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for subscription plans - read only for users"""
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [permissions.AllowAny]  # Public access for pricing display
    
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
    
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create a new subscription for the user"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        plan_id = serializer.validated_data['plan_id']
        billing_interval = serializer.validated_data['billing_interval']
        
        # Check if user already has an active subscription
        if hasattr(user, 'subscription') and user.subscription.is_active():
            return Response(
                {'error': 'User already has an active subscription. Please upgrade or cancel first.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response(
                {'error': 'Invalid subscription plan.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate end date
        if billing_interval == 'yearly':
            end_date = timezone.now() + timedelta(days=365)
            amount = plan.price_yearly
        else:
            end_date = timezone.now() + timedelta(days=30)
            amount = plan.price_monthly
        
        # Create or update subscription
        subscription, created = UserSubscription.objects.update_or_create(
            user=user,
            defaults={
                'plan': plan,
                'status': 'active',
                'billing_interval': billing_interval,
                'end_date': end_date,
                'amount_paid': amount,
                'auto_renew': True
            }
        )
        
        # Create history record
        SubscriptionHistory.objects.create(
            user=user,
            subscription=subscription,
            action='created' if created else 'upgraded',
            new_plan=plan,
            amount=amount,
            notes=f'Subscription {"created" if created else "upgraded"} via API'
        )
        
        response_serializer = UserSubscriptionSerializer(subscription)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a subscription"""
        subscription = self.get_object()
        
        if subscription.status == 'canceled':
            return Response(
                {'error': 'Subscription is already canceled.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        old_status = subscription.status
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
        
        # Calculate prorated amount and new end date
        current_price = new_plan.get_price(subscription.billing_interval)
        
        # For simplicity, extend end date based on new plan
        if subscription.billing_interval == 'yearly':
            subscription.end_date = timezone.now() + timedelta(days=365)
        else:
            subscription.end_date = timezone.now() + timedelta(days=30)
        
        subscription.plan = new_plan
        subscription.amount_paid = current_price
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
            amount=current_price,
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


class PlanFeatureViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for plan features - read only"""
    queryset = PlanFeature.objects.filter(is_active=True)
    serializer_class = PlanFeatureSerializer
    permission_classes = [permissions.AllowAny]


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
