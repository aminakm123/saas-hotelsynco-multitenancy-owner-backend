from django.core.management.base import BaseCommand
from decimal import Decimal
from common.models import SubscriptionPlan, PlanFeature, SubscriptionPlanFeature


class Command(BaseCommand):
    help = 'Create initial subscription plans and features'

    def handle(self, *args, **options):
        self.stdout.write('Setting up subscription plans and features...')
        
        # Create features
        features_data = [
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
        
        features = {}
        for feature_data in features_data:
            feature, created = PlanFeature.objects.get_or_create(
                feature_key=feature_data['feature_key'],
                defaults=feature_data
            )
            features[feature_data['feature_key']] = feature
            if created:
                self.stdout.write(f'Created feature: {feature.name}')
        
        # Create subscription plans
        plans_data = [
            {
                'name': 'Starter',
                'plan_type': 'starter',
                'description': 'Perfect for small hotels',
                'price_monthly': Decimal('1899.00'),
                'price_yearly': Decimal('18990.00'),  # ~17% discount
                'max_rooms': 30,
                'max_properties': 1,
                'is_active': True,
                'is_popular': False
            },
            {
                'name': 'Professional',
                'plan_type': 'professional',
                'description': 'Most popular for growing hotels',
                'price_monthly': Decimal('4000.00'),
                'price_yearly': Decimal('38400.00'),  # 20% discount
                'max_rooms': 80,
                'max_properties': 1,
                'is_active': True,
                'is_popular': True
            },
            {
                'name': 'Enterprise',
                'plan_type': 'enterprise',
                'description': 'For hotel chains and large properties',
                'price_monthly': Decimal('9999.00'),
                'price_yearly': Decimal('99990.00'),  # ~17% discount
                'max_rooms': 999,
                'max_properties': 10,
                'is_active': True,
                'is_popular': False
            }
        ]
        
        for plan_data in plans_data:
            plan, created = SubscriptionPlan.objects.get_or_create(
                plan_type=plan_data['plan_type'],
                defaults=plan_data
            )
            if created:
                self.stdout.write(f'Created plan: {plan.name}')
            
            # Define features for each plan
            plan_features = {}
            
            if plan.plan_type == 'starter':
                plan_features = {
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
                }
            
            elif plan.plan_type == 'professional':
                plan_features = {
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
                }
            
            elif plan.plan_type == 'enterprise':
                plan_features = {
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
            
            # Create plan-feature relationships
            for feature_key, feature_config in plan_features.items():
                if feature_key in features:
                    feature = features[feature_key]
                    plan_feature, created = SubscriptionPlanFeature.objects.get_or_create(
                        plan=plan,
                        feature=feature,
                        defaults={
                            'value_int': feature_config.get('value_int'),
                            'value_bool': feature_config.get('value_bool', False),
                            'value_text': feature_config.get('value_text', ''),
                            'is_included': feature_config.get('is_included', True)
                        }
                    )
                    if created:
                        self.stdout.write(f'  - Added feature "{feature.name}" to {plan.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                'Successfully set up subscription plans and features!'
            )
        )
        
        # Display summary
        self.stdout.write('\n=== SUMMARY ===')
        self.stdout.write(f'Features created: {PlanFeature.objects.count()}')
        self.stdout.write(f'Plans created: {SubscriptionPlan.objects.count()}')
        self.stdout.write(f'Plan-Feature relationships: {SubscriptionPlanFeature.objects.count()}')
        
        self.stdout.write('\n=== PRICING ===')
        for plan in SubscriptionPlan.objects.all():
            self.stdout.write(f'{plan.name}: ₹{plan.price_monthly}/month, ₹{plan.price_yearly}/year')
