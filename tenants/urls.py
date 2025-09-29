from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create router for subscription-related viewsets
subscription_router = DefaultRouter()
subscription_router.register(r'subscription-plans', views.SubscriptionPlanViewSet, basename='subscription-plans')
subscription_router.register(r'subscriptions', views.UserSubscriptionViewSet, basename='subscriptions')
subscription_router.register(r'plan-features', views.PlanFeatureViewSet, basename='plan-features')
subscription_router.register(r'plan-feature-relationships', views.SubscriptionPlanFeatureViewSet, basename='plan-feature-relationships')

urlpatterns = [
    # Tenant management
    path('create/', views.create_tenant, name='create_tenant'),
    path('signup/', views.tenant_signup, name='tenant_signup'),
    path('list/', views.list_tenants, name='list_tenants'),
    path('stats/', views.tenant_stats, name='tenant_stats'),
    
    # Admin creation and admin login
    path(
        "admin/create/",
        views.AdminSignupAPI.as_view({"post": "post"}),
        name="admin-create"
    ),
    path(
        "admin/login/",
        views.AdminLoginAPI.as_view({"post": "post"}),
        name="admin-login"
    ),
    
    # Subscription and pricing APIs
    path('', include(subscription_router.urls)),
    
    # Additional subscription endpoints
    path('subscription/status/', views.subscription_status, name='subscription_status'),
    path('subscription/check-feature/', views.check_feature_access, name='check_feature_access'),
    path('subscription/pricing/', views.get_pricing_plans, name='get_pricing_plans'),
    path('subscription/compare/', views.compare_plans, name='compare_plans'),
    path('subscription/upgrade/', views.upgrade_subscription, name='upgrade_subscription'),
    path('subscription/cancel/', views.cancel_subscription, name='cancel_subscription'),
    path('subscription/reactivate/', views.reactivate_subscription, name='reactivate_subscription'),
    path('subscription/history/', views.get_subscription_history, name='get_subscription_history'),
    
    # Feature management
    path('features/', views.list_features, name='list_features'),
    path('features/<str:feature_key>/', views.get_feature_details, name='get_feature_details'),
    
    # Plan management
    path('plans/', views.list_plans, name='list_plans'),
    path('plans/<int:plan_id>/', views.get_plan_details, name='get_plan_details'),
    path('plans/<int:plan_id>/features/', views.get_plan_features, name='get_plan_features'),
    
    # Admin management endpoints
    path('admin/plans/create/', views.create_subscription_plan, name='create_subscription_plan'),
    path('admin/features/create/', views.create_plan_feature, name='create_plan_feature'),
    path('admin/plans/assign-feature/', views.assign_feature_to_plan, name='assign_feature_to_plan'),
    path('admin/plans/bulk-create/', views.bulk_create_plans, name='bulk_create_plans'),
    path('admin/features/bulk-create/', views.bulk_create_features, name='bulk_create_features'),
    path('admin/setup-default-system/', views.setup_default_subscription_system, name='setup_default_subscription_system'),
    
    # Tenant Authentication endpoints
    path('auth/login/', views.tenant_login, name='tenant_login'),
    path('auth/signup-login/', views.tenant_signup_login, name='tenant_signup_login'),
    path('auth/logout/', views.tenant_logout, name='tenant_logout'),
    path('auth/refresh/', views.tenant_refresh_token, name='tenant_refresh_token'),
    path('auth/profile/', views.tenant_user_profile, name='tenant_user_profile'),
] 