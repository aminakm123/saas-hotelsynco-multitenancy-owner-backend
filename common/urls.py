from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, ProductViewSet, OrderViewSet, DashboardViewSet, 
    user_signup, SubscriptionPlanViewSet, UserSubscriptionViewSet, 
    PlanFeatureViewSet, subscription_status, check_feature_access
)

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'products', ProductViewSet)
router.register(r'orders', OrderViewSet)
router.register(r'dashboard', DashboardViewSet, basename='dashboard')

# Subscription related routes
router.register(r'subscription-plans', SubscriptionPlanViewSet, basename='subscription-plans')
router.register(r'subscriptions', UserSubscriptionViewSet, basename='subscriptions')
router.register(r'plan-features', PlanFeatureViewSet, basename='plan-features')

urlpatterns = [
    # User management
    path('users/signup/', user_signup, name='user_signup'),
    
    # Subscription status and feature access
    path('subscription/status/', subscription_status, name='subscription_status'),
    path('subscription/check-feature/', check_feature_access, name='check_feature_access'),
    
    # Router URLs
    path('', include(router.urls)),
] 