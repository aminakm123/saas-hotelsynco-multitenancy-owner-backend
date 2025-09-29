from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import timedelta

class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Super Admin'),
        ('tenant_admin', 'Tenant Admin'),
        ('user', 'Regular User'),
    ]
    
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')

    def is_tenant_admin(self):
        return self.role == 'tenant_admin'

    def is_regular_user(self):
        return self.role == 'user'

class Product(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Price at the time of purchase

    def __str__(self):
        return f"{self.quantity}x {self.product.name} in Order #{self.order.id}"


class SubscriptionPlan(models.Model):
    """Model representing different subscription plans"""
    PLAN_TYPES = [
        ('starter', 'Starter'),
        ('professional', 'Professional'),
        ('enterprise', 'Enterprise'),
    ]
    
    BILLING_INTERVALS = [
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]
    
    name = models.CharField(max_length=100)
    plan_type = models.CharField(max_length=20, choices=PLAN_TYPES, unique=True)
    description = models.TextField()
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    is_active = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    max_rooms = models.IntegerField(default=30)
    max_properties = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['price_monthly']
    
    def __str__(self):
        return f"{self.name} - {self.plan_type}"
    
    def get_price(self, billing_interval='monthly'):
        """Get price based on billing interval"""
        return self.price_yearly if billing_interval == 'yearly' else self.price_monthly
    
    def get_yearly_savings(self):
        """Calculate yearly savings percentage"""
        if self.price_monthly > 0:
            yearly_equivalent = self.price_monthly * 12
            savings = yearly_equivalent - self.price_yearly
            return (savings / yearly_equivalent) * 100
        return 0


class PlanFeature(models.Model):
    """Features that can be included in subscription plans"""
    FEATURE_TYPES = [
        ('limit', 'Limit Feature'),
        ('boolean', 'Boolean Feature'),
        ('text', 'Text Feature'),
    ]
    
    name = models.CharField(max_length=100)
    feature_key = models.CharField(max_length=50, unique=True)  # e.g., 'max_rooms', 'manager_dashboard'
    description = models.TextField()
    feature_type = models.CharField(max_length=10, choices=FEATURE_TYPES, default='boolean')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name


class SubscriptionPlanFeature(models.Model):
    """Many-to-many relationship between plans and features with values"""
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name='plan_features')
    feature = models.ForeignKey(PlanFeature, on_delete=models.CASCADE, related_name='feature_plans')
    
    # For different feature types
    value_int = models.IntegerField(null=True, blank=True)  # For limit features
    value_bool = models.BooleanField(default=False)  # For boolean features
    value_text = models.CharField(max_length=255, blank=True)  # For text features
    
    is_included = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('plan', 'feature')
    
    def __str__(self):
        return f"{self.plan.name} - {self.feature.name}"
    
    def get_value(self):
        """Get the appropriate value based on feature type"""
        if self.feature.feature_type == 'limit':
            return self.value_int
        elif self.feature.feature_type == 'boolean':
            return self.value_bool
        else:
            return self.value_text


class UserSubscription(models.Model):
    """User's current subscription"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('canceled', 'Canceled'),
        ('expired', 'Expired'),
        ('trial', 'Trial'),
        ('suspended', 'Suspended'),
    ]
    
    BILLING_INTERVALS = [
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name='subscriptions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='trial')
    billing_interval = models.CharField(max_length=10, choices=BILLING_INTERVALS, default='monthly')
    
    # Dates
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    trial_end_date = models.DateTimeField(null=True, blank=True)
    canceled_at = models.DateTimeField(null=True, blank=True)
    
    # Payment
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='USD')
    
    # Auto-renewal
    auto_renew = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.plan.name} ({self.status})"
    
    def is_active(self):
        """Check if subscription is currently active"""
        from django.utils import timezone
        return self.status == 'active' and self.end_date > timezone.now()
    
    def is_trial(self):
        """Check if user is on trial"""
        from django.utils import timezone
        return (self.status == 'trial' and 
                self.trial_end_date and 
                self.trial_end_date > timezone.now())
    
    def days_remaining(self):
        """Get days remaining in subscription"""
        from django.utils import timezone
        if self.end_date > timezone.now():
            return (self.end_date - timezone.now()).days
        return 0
    
    def get_feature_value(self, feature_key):
        """Get value of a specific feature for this subscription"""
        try:
            plan_feature = self.plan.plan_features.get(feature__feature_key=feature_key)
            return plan_feature.get_value() if plan_feature.is_included else None
        except SubscriptionPlanFeature.DoesNotExist:
            return None


class SubscriptionHistory(models.Model):
    """Track subscription changes and payments"""
    ACTION_TYPES = [
        ('created', 'Subscription Created'),
        ('upgraded', 'Plan Upgraded'),
        ('downgraded', 'Plan Downgraded'),
        ('renewed', 'Subscription Renewed'),
        ('canceled', 'Subscription Canceled'),
        ('suspended', 'Subscription Suspended'),
        ('reactivated', 'Subscription Reactivated'),
        ('payment_success', 'Payment Successful'),
        ('payment_failed', 'Payment Failed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscription_history')
    subscription = models.ForeignKey(UserSubscription, on_delete=models.CASCADE, related_name='history')
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    old_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name='old_subscriptions')
    new_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name='new_subscriptions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.action} at {self.created_at}"
