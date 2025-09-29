from rest_framework import serializers
from .models import (
    User, Product, Order, OrderItem,
    SubscriptionPlan, PlanFeature, SubscriptionPlanFeature,
    UserSubscription, SubscriptionHistory
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'phone', 'address')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = OrderItem
        fields = ('id', 'product', 'product_name', 'quantity', 'price')

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user_details = UserSerializer(source='user', read_only=True)

    class Meta:
        model = Order
        fields = ('id', 'user', 'user_details', 'status', 'total_amount', 'items', 'created_at', 'updated_at')
        read_only_fields = ('total_amount',)


class PlanFeatureSerializer(serializers.ModelSerializer):
    """Serializer for plan features"""
    class Meta:
        model = PlanFeature
        fields = ('id', 'name', 'feature_key', 'description', 'feature_type', 'is_active')


class SubscriptionPlanFeatureSerializer(serializers.ModelSerializer):
    """Serializer for plan-feature relationships"""
    feature = PlanFeatureSerializer(read_only=True)
    value = serializers.SerializerMethodField()
    
    class Meta:
        model = SubscriptionPlanFeature
        fields = ('id', 'feature', 'value', 'is_included')
    
    def get_value(self, obj):
        """Get the appropriate value based on feature type"""
        return obj.get_value()


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    """Serializer for subscription plans"""
    features = SubscriptionPlanFeatureSerializer(source='plan_features', many=True, read_only=True)
    yearly_savings = serializers.SerializerMethodField()
    
    class Meta:
        model = SubscriptionPlan
        fields = (
            'id', 'name', 'plan_type', 'description', 'price_monthly', 
            'price_yearly', 'is_active', 'is_popular', 'max_rooms', 
            'max_properties', 'features', 'yearly_savings', 'created_at'
        )
    
    def get_yearly_savings(self, obj):
        """Get yearly savings percentage"""
        return round(obj.get_yearly_savings(), 1)


class SubscriptionPlanDetailSerializer(SubscriptionPlanSerializer):
    """Detailed serializer for subscription plans with all features"""
    all_features = serializers.SerializerMethodField()
    
    class Meta(SubscriptionPlanSerializer.Meta):
        fields = SubscriptionPlanSerializer.Meta.fields + ('all_features',)
    
    def get_all_features(self, obj):
        """Get all features with their status for this plan"""
        all_features = PlanFeature.objects.filter(is_active=True)
        result = []
        
        for feature in all_features:
            try:
                plan_feature = obj.plan_features.get(feature=feature)
                result.append({
                    'feature': PlanFeatureSerializer(feature).data,
                    'value': plan_feature.get_value(),
                    'is_included': plan_feature.is_included
                })
            except SubscriptionPlanFeature.DoesNotExist:
                result.append({
                    'feature': PlanFeatureSerializer(feature).data,
                    'value': None,
                    'is_included': False
                })
        
        return result


class UserSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for user subscriptions"""
    plan = SubscriptionPlanSerializer(read_only=True)
    plan_id = serializers.IntegerField(write_only=True)
    days_remaining = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    is_trial = serializers.SerializerMethodField()
    
    class Meta:
        model = UserSubscription
        fields = (
            'id', 'plan', 'plan_id', 'status', 'billing_interval',
            'start_date', 'end_date', 'trial_end_date', 'amount_paid',
            'currency', 'auto_renew', 'days_remaining', 'is_active',
            'is_trial', 'created_at', 'updated_at'
        )
        read_only_fields = ('start_date', 'created_at', 'updated_at')
    
    def get_days_remaining(self, obj):
        return obj.days_remaining()
    
    def get_is_active(self, obj):
        return obj.is_active()
    
    def get_is_trial(self, obj):
        return obj.is_trial()


class SubscriptionHistorySerializer(serializers.ModelSerializer):
    """Serializer for subscription history"""
    user = UserSerializer(read_only=True)
    old_plan = SubscriptionPlanSerializer(read_only=True)
    new_plan = SubscriptionPlanSerializer(read_only=True)
    
    class Meta:
        model = SubscriptionHistory
        fields = (
            'id', 'user', 'action', 'old_plan', 'new_plan', 
            'amount', 'notes', 'created_at'
        )


class PricingPlansSerializer(serializers.Serializer):
    """Serializer for pricing plans display on frontend"""
    plans = SubscriptionPlanSerializer(many=True)
    features = PlanFeatureSerializer(many=True)
    
    def to_representation(self, instance):
        """Custom representation for frontend pricing display"""
        plans_data = SubscriptionPlanSerializer(instance['plans'], many=True).data
        features_data = PlanFeatureSerializer(instance['features'], many=True).data
        
        return {
            'plans': plans_data,
            'features': features_data,
            'comparison': self._build_comparison_matrix(instance['plans'], instance['features'])
        }
    
    def _build_comparison_matrix(self, plans, features):
        """Build feature comparison matrix for plans"""
        matrix = []
        
        for feature in features:
            feature_row = {
                'feature': PlanFeatureSerializer(feature).data,
                'plans': {}
            }
            
            for plan in plans:
                try:
                    plan_feature = plan.plan_features.get(feature=feature)
                    feature_row['plans'][plan.plan_type] = {
                        'value': plan_feature.get_value(),
                        'included': plan_feature.is_included
                    }
                except SubscriptionPlanFeature.DoesNotExist:
                    feature_row['plans'][plan.plan_type] = {
                        'value': None,
                        'included': False
                    }
            
            matrix.append(feature_row)
        
        return matrix


class SubscriptionCreateSerializer(serializers.Serializer):
    """Serializer for creating new subscriptions"""
    plan_id = serializers.IntegerField()
    billing_interval = serializers.ChoiceField(choices=UserSubscription.BILLING_INTERVALS)
    payment_method = serializers.CharField(max_length=50, required=False)
    
    def validate_plan_id(self, value):
        """Validate plan exists and is active"""
        try:
            plan = SubscriptionPlan.objects.get(id=value, is_active=True)
            return value
        except SubscriptionPlan.DoesNotExist:
            raise serializers.ValidationError("Invalid or inactive subscription plan.")


class SubscriptionUpdateSerializer(serializers.Serializer):
    """Serializer for updating subscriptions"""
    auto_renew = serializers.BooleanField(required=False)
    billing_interval = serializers.ChoiceField(
        choices=UserSubscription.BILLING_INTERVALS, 
        required=False
    ) 