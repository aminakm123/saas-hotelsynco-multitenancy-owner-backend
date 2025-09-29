# Subscription & Pricing API Documentation

## Overview
This document describes the comprehensive subscription and pricing API endpoints available in the HotelSynco SaaS platform. The APIs provide functionality for managing subscription plans, features, user subscriptions, and pricing information.

## Base URL
- **Development**: `http://localhost:8000/api/`
- **Production**: `https://yourdomain.com/api/`

## Authentication
Most endpoints require authentication using JWT tokens. Include the token in the Authorization header:
```
Authorization: Bearer <your_jwt_token>
```

## API Endpoints

### 1. Tenant Authentication

#### Tenant Login
```http
POST /api/tenants/auth/login/
```
**Description**: Authenticate a user within a specific tenant schema
**Permissions**: Public (no authentication required)
**Body**:
```json
{
  "domain": "myhotel.localhost",
  "username": "admin@myhotel.com",
  "password": "your_password"
}
```
**Response**: User details, tenant info, and JWT tokens

#### Tenant Signup + Login
```http
POST /api/tenants/auth/signup-login/
```
**Description**: Create a new tenant and automatically log in the admin user
**Permissions**: Public (no authentication required)
**Body**:
```json
{
  "name": "My Hotel",
  "domain": "myhotel.localhost",
  "admin_username": "admin",
  "admin_email": "admin@myhotel.com",
  "admin_password": "secure_password",
  "trial_days": 30
}
```
**Response**: New tenant details, admin user info, and JWT tokens

#### Tenant Logout
```http
POST /api/tenants/auth/logout/
```
**Description**: Logout and invalidate refresh token
**Permissions**: Authenticated users
**Body**:
```json
{
  "refresh": "your_refresh_token"
}
```

#### Refresh Token
```http
POST /api/tenants/auth/refresh/
```
**Description**: Get new access token using refresh token
**Permissions**: Public (no authentication required)
**Body**:
```json
{
  "refresh": "your_refresh_token"
}
```

#### Get User Profile
```http
GET /api/tenants/auth/profile/
```
**Description**: Get current tenant user profile
**Permissions**: Authenticated users
**Headers**: `Authorization: Bearer <access_token>`

### 2. Subscription Plans

#### Get All Plans
```http
GET /api/subscription-plans/
```
**Description**: Retrieve all active subscription plans
**Permissions**: Public (no authentication required)
**Response**: List of subscription plans with basic information

#### Create New Plan
```http
POST /api/subscription-plans/
```
**Description**: Create a new subscription plan
**Permissions**: Admin users only
**Body**:
```json
{
  "name": "Custom Plan",
  "plan_type": "custom",
  "description": "Custom plan description",
  "price_monthly": "2500.00",
  "price_yearly": "25000.00",
  "max_rooms": 50,
  "max_properties": 2,
  "is_active": true,
  "is_popular": false
}
```

#### Update Plan
```http
PUT /api/subscription-plans/{id}/
PATCH /api/subscription-plans/{id}/
```
**Description**: Update an existing subscription plan
**Permissions**: Admin users only

#### Delete Plan
```http
DELETE /api/subscription-plans/{id}/
```
**Description**: Delete a subscription plan
**Permissions**: Admin users only

#### Get Plan Details
```http
GET /api/subscription-plans/{id}/
```
**Description**: Get detailed information about a specific plan
**Permissions**: Public
**Response**: Detailed plan information including all features

#### Get Pricing Information
```http
GET /api/subscription-plans/pricing/
```
**Description**: Get all plans and features for pricing page display
**Permissions**: Public
**Response**: Complete pricing data with feature comparison

#### Get Plan Features
```http
GET /api/subscription-plans/{id}/features/
```
**Description**: Get all features for a specific plan
**Permissions**: Public
**Response**: Plan details with feature breakdown

### 2. User Subscriptions

#### Get Current Subscription
```http
GET /api/subscriptions/current/
```
**Description**: Get current user's active subscription
**Permissions**: Authenticated users only
**Response**: User's current subscription details

#### Create/Update Subscription
```http
POST /api/subscriptions/
```
**Description**: Create a new subscription or update existing one
**Permissions**: Authenticated users only
**Body**:
```json
{
  "plan_id": 1,
  "billing_interval": "monthly"
}
```

#### Cancel Subscription
```http
POST /api/subscriptions/{id}/cancel/
```
**Description**: Cancel an active subscription
**Permissions**: Authenticated users only (subscription owner)
**Response**: Updated subscription details

#### Reactivate Subscription
```http
POST /api/subscriptions/{id}/reactivate/
```
**Description**: Reactivate a canceled subscription (within grace period)
**Permissions**: Authenticated users only (subscription owner)
**Response**: Reactivated subscription details

#### Upgrade/Downgrade Plan
```http
POST /api/subscriptions/{id}/upgrade/
```
**Description**: Change subscription to a different plan
**Permissions**: Authenticated users only (subscription owner)
**Body**:
```json
{
  "plan_id": 2
}
```

#### Get Subscription History
```http
GET /api/subscriptions/history/
```
**Description**: Get user's subscription change history
**Permissions**: Authenticated users only
**Response**: List of subscription changes and actions

### 3. Plan Features

#### List All Features
```http
GET /api/plan-features/
```
**Description**: Get all available plan features
**Permissions**: Public
**Response**: List of all features

#### Create New Feature
```http
POST /api/plan-features/
```
**Description**: Create a new plan feature
**Permissions**: Admin users only
**Body**:
```json
{
  "name": "Custom Feature",
  "feature_key": "custom_feature",
  "description": "Custom feature description",
  "feature_type": "boolean"
}
```

#### Update Feature
```http
PUT /api/plan-features/{id}/
PATCH /api/plan-features/{id}/
```
**Description**: Update an existing plan feature
**Permissions**: Admin users only

#### Delete Feature
```http
DELETE /api/plan-features/{id}/
```
**Description**: Delete a plan feature
**Permissions**: Admin users only

#### Get Feature Details
```http
GET /api/plan-features/{id}/
```
**Description**: Get detailed information about a specific feature
**Permissions**: Public
**Response**: Feature details

### 4. Additional Subscription Endpoints

#### Check Subscription Status
```http
GET /api/subscription/status/
```
**Description**: Check if user has an active subscription
**Permissions**: Public (returns different data for authenticated users)
**Response**: Subscription status information

#### Check Feature Access
```http
POST /api/subscription/check-feature/
```
**Description**: Check if user has access to a specific feature
**Permissions**: Authenticated users only
**Body**:
```json
{
  "feature_key": "max_rooms"
}
```

#### Get Pricing Plans
```http
GET /api/subscription/pricing/
```
**Description**: Get comprehensive pricing information
**Permissions**: Public
**Response**: Complete pricing data with feature matrix

#### Compare Plans
```http
GET /api/subscription/compare/
```
**Description**: Compare different subscription plans side by side
**Permissions**: Public
**Response**: Plan comparison data

#### Upgrade Subscription
```http
POST /api/subscription/upgrade/
```
**Description**: Upgrade user's subscription to a different plan
**Permissions**: Authenticated users only
**Body**:
```json
{
  "plan_id": 2,
  "billing_interval": "yearly"
}
```

#### Cancel Subscription
```http
POST /api/subscription/cancel/
```
**Description**: Cancel user's subscription
**Permissions**: Authenticated users only
**Response**: Cancellation confirmation

#### Reactivate Subscription
```http
POST /api/subscription/reactivate/
```
**Description**: Reactivate a canceled subscription
**Permissions**: Authenticated users only
**Response**: Reactivation confirmation

#### Get Subscription History
```http
GET /api/subscription/history/
```
**Description**: Get user's subscription history
**Permissions**: Authenticated users only
**Response**: List of subscription changes

### 5. Feature Management

#### List Features
```http
GET /api/features/
```
**Description**: List all available features
**Permissions**: Public
**Response**: List of features

#### Get Feature Details
```http
GET /api/features/{feature_key}/
```
**Description**: Get details of a specific feature by key
**Permissions**: Public
**Response**: Feature details

### 6. Plan Management

#### List Plans
```http
GET /api/plans/
```
**Description**: List all available subscription plans
**Permissions**: Public
**Response**: List of plans

#### Get Plan Details
```http
GET /api/plans/{plan_id}/
```
**Description**: Get details of a specific plan
**Permissions**: Public
**Response**: Plan details

#### Get Plan Features
```http
GET /api/plans/{plan_id}/features/
```
**Description**: Get all features for a specific plan
**Permissions**: Public
**Response**: Plan with feature breakdown

### 7. Admin Management Endpoints

#### Create Subscription Plan
```http
POST /api/tenants/admin/plans/create/
```
**Description**: Create a new subscription plan
**Permissions**: Admin users only
**Body**: Same as POST /api/subscription-plans/

#### Create Plan Feature
```http
POST /api/tenants/admin/features/create/
```
**Description**: Create a new plan feature
**Permissions**: Admin users only
**Body**: Same as POST /api/plan-features/

#### Assign Feature to Plan
```http
POST /api/tenants/admin/plans/assign-feature/
```
**Description**: Assign a feature to a plan with specific values
**Permissions**: Admin users only
**Body**:
```json
{
  "plan_id": 1,
  "feature_id": 2,
  "value_int": 100,
  "value_bool": true,
  "value_text": "",
  "is_included": true
}
```

#### Bulk Create Plans
```http
POST /api/tenants/admin/plans/bulk-create/
```
**Description**: Create multiple subscription plans at once
**Permissions**: Admin users only
**Body**:
```json
{
  "plans": [
    {
      "name": "Plan 1",
      "plan_type": "plan1",
      "description": "Description 1",
      "price_monthly": "1000.00",
      "price_yearly": "10000.00",
      "max_rooms": 25,
      "max_properties": 1
    },
    {
      "name": "Plan 2",
      "plan_type": "plan2",
      "description": "Description 2",
      "price_monthly": "2000.00",
      "price_yearly": "20000.00",
      "max_rooms": 50,
      "max_properties": 2
    }
  ]
}
```

#### Bulk Create Features
```http
POST /api/tenants/admin/features/bulk-create/
```
**Description**: Create multiple plan features at once
**Permissions**: Admin users only
**Body**:
```json
{
  "features": [
    {
      "name": "Feature 1",
      "feature_key": "feature1",
      "description": "Description 1",
      "feature_type": "boolean"
    },
    {
      "name": "Feature 2",
      "feature_key": "feature2",
      "description": "Description 2",
      "feature_type": "limit"
    }
  ]
}
```

#### Setup Default Subscription System
```http
POST /api/tenants/admin/setup-default-system/
```
**Description**: Setup the complete default subscription system (alternative to management command)
**Permissions**: Admin users only
**Body**: No body required
**Response**: Complete setup confirmation with counts

## Data Models

### SubscriptionPlan
```json
{
  "id": 1,
  "name": "Professional",
  "plan_type": "professional",
  "description": "Most popular for growing hotels",
  "price_monthly": "4000.00",
  "price_yearly": "38400.00",
  "is_active": true,
  "is_popular": true,
  "max_rooms": 80,
  "max_properties": 1,
  "yearly_savings": 20.0,
  "features": [...]
}
```

### PlanFeature
```json
{
  "id": 1,
  "name": "Maximum Rooms",
  "feature_key": "max_rooms",
  "description": "Number of rooms you can manage",
  "feature_type": "limit",
  "is_active": true
}
```

### UserSubscription
```json
{
  "id": 1,
  "plan": {...},
  "status": "active",
  "billing_interval": "monthly",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-02-01T00:00:00Z",
  "amount_paid": "4000.00",
  "currency": "INR",
  "auto_renew": true,
  "days_remaining": 15,
  "is_active": true,
  "is_trial": false
}
```

## Error Responses

All endpoints return consistent error responses:

```json
{
  "error": "Error message description"
}
```

Common HTTP status codes:
- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

## Rate Limiting

- Public endpoints: 100 requests per minute
- Authenticated endpoints: 1000 requests per minute
- Admin endpoints: 5000 requests per minute

## Examples

### Tenant Authentication

#### Tenant Login
```bash
curl -X POST http://localhost:8000/api/tenants/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "domain": "myhotel.localhost",
    "username": "admin@myhotel.com",
    "password": "admin123"
  }'
```

#### Create New Tenant and Login
```bash
curl -X POST http://localhost:8000/api/tenants/auth/signup-login/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Grand Hotel",
    "domain": "grandhotel.localhost",
    "admin_username": "admin",
    "admin_email": "admin@grandhotel.com",
    "admin_password": "secure123",
    "trial_days": 30
  }'
```

#### Refresh Access Token
```bash
curl -X POST http://localhost:8000/api/tenants/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": "your_refresh_token_here"
  }'
```

#### Get User Profile
```bash
curl -X GET http://localhost:8000/api/tenants/auth/profile/ \
  -H "Authorization: Bearer your_access_token_here"
```

#### Tenant Logout
```bash
curl -X POST http://localhost:8000/api/tenants/auth/logout/ \
  -H "Authorization: Bearer your_access_token_here" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": "your_refresh_token_here"
  }'
```

### Creating a Subscription
```bash
curl -X POST http://localhost:8000/api/subscriptions/ \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "plan_id": 2,
    "billing_interval": "yearly"
  }'
```

### Creating a Subscription Plan (Admin)
```bash
curl -X POST http://localhost:8000/api/tenants/subscription-plans/ \
  -H "Authorization: Bearer <your_admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Custom Plan",
    "plan_type": "custom",
    "description": "Custom plan for specific needs",
    "price_monthly": "3000.00",
    "price_yearly": "30000.00",
    "max_rooms": 60,
    "max_properties": 1,
    "is_active": true,
    "is_popular": false
  }'
```

### Creating a Plan Feature (Admin)
```bash
curl -X POST http://localhost:8000/api/tenants/plan-features/ \
  -H "Authorization: Bearer <your_admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Custom Feature",
    "feature_key": "custom_feature",
    "description": "A custom feature for plans",
    "feature_type": "boolean"
  }'
```

### Assigning Feature to Plan (Admin)
```bash
curl -X POST http://localhost:8000/api/tenants/admin/plans/assign-feature/ \
  -H "Authorization: Bearer <your_admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "plan_id": 1,
    "feature_id": 5,
    "value_bool": true,
    "is_included": true
  }'
```

### Setup Default System (Admin)
```bash
curl -X POST http://localhost:8000/api/tenants/admin/setup-default-system/ \
  -H "Authorization: Bearer <your_admin_token>" \
  -H "Content-Type: application/json"
```

### Getting Pricing Information
```bash
curl -X GET http://localhost:8000/api/subscription/pricing/ \
  -H "Content-Type: application/json"
```

### Checking Feature Access
```bash
curl -X POST http://localhost:8000/api/subscription/check-feature/ \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "feature_key": "max_rooms"
  }'
```

## Support

For API support or questions, please contact:
- Email: support@hotelsynco.com
- Documentation: https://docs.hotelsynco.com/api
- Developer Portal: https://developers.hotelsynco.com
