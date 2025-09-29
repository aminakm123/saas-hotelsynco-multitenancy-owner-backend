# API Documentation - Django Multi-Tenant SaaS Platform

## 📋 Table of Contents
- [Authentication](#authentication)
- [Tenant Management](#tenant-management)
- [User Management](#user-management)
- [Product Management](#product-management)
- [Order Management](#order-management)
- [Dashboard Analytics](#dashboard-analytics)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [Pagination](#pagination)

## 🔐 Authentication

The platform uses JWT (JSON Web Tokens) for authentication. All protected endpoints require an `Authorization` header with a valid JWT token.

### Authentication Flow
1. **Tenant Signup**: Create a new tenant and admin user
2. **Login**: Get JWT access and refresh tokens
3. **API Access**: Use access token for protected endpoints
4. **Token Refresh**: Use refresh token to get new access token

### Base URLs
- **Platform**: `http://localhost:8000`
- **Tenant**: `http://{tenant_domain}.localhost:8000`

---

## 🏢 Tenant Management

### Create New Tenant
Creates a new tenant with isolated database schema and admin user.

**Endpoint:** `POST /api/tenants/signup/`  
**Authentication:** None (Public endpoint)  
**Domain:** Platform domain (`localhost:8000`)

#### Request
```http
POST http://localhost:8000/api/tenants/signup/
Content-Type: application/json

{
    "name": "ABC Corporation",
    "domain": "abccorp.localhost",
    "admin_email": "admin@abccorp.com",
    "admin_password": "securepassword123",
    "trial_days": 30
}
```

#### Request Parameters
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Company/tenant name |
| `domain` | string | Yes | Subdomain for tenant (e.g., `company.localhost`) |
| `admin_email` | string | Yes | Admin user email |
| `admin_password` | string | Yes | Admin user password |
| `trial_days` | integer | No | Trial period in days (default: 30) |

#### Response (201 Created)
```json
{
    "message": "Tenant and admin user created successfully. Please log in at your domain.",
    "tenant": {
        "name": "ABC Corporation",
        "schema_name": "abc_corporation",
        "domain": "abccorp.localhost",
        "admin_username": "admin@abccorp.com"
    }
}
```

#### Error Responses
- **400 Bad Request**: Missing required fields
- **500 Internal Server Error**: Database or schema creation error

---

## 🔐 Authentication

### Login (Get JWT Tokens)
Authenticate user and receive JWT tokens.

**Endpoint:** `POST /api/jwt/login/`  
**Authentication:** None  
**Domain:** Tenant domain

#### Request
```http
POST http://abccorp.localhost:8000/api/jwt/login/
Content-Type: application/json

{
    "username": "admin@abccorp.com",
    "password": "securepassword123"
}
```

#### Response (200 OK)
```json
{
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Refresh Token
Get new access token using refresh token.

**Endpoint:** `POST /api/jwt/refresh/`  
**Authentication:** None  
**Domain:** Tenant domain

#### Request
```http
POST http://abccorp.localhost:8000/api/jwt/refresh/
Content-Type: application/json

{
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Response (200 OK)
```json
{
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

---

## 👥 User Management

### Create User (Signup)
Register a new user within a tenant.

**Endpoint:** `POST /api/users/signup/`  
**Authentication:** None (Public for tenant)  
**Domain:** Tenant domain

#### Request
```http
POST http://abccorp.localhost:8000/api/users/signup/
Content-Type: application/json

{
    "username": "john_doe",
    "email": "john@abccorp.com",
    "password": "userpassword123",
    "role": "regular_user",
    "first_name": "John",
    "last_name": "Doe",
    "phone": "+1234567890",
    "address": "123 Main St, City, State"
}
```

#### Request Parameters
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `username` | string | Yes | Unique username |
| `email` | string | Yes | User email address |
| `password` | string | Yes | User password |
| `role` | string | No | User role (default: `regular_user`) |
| `first_name` | string | No | First name |
| `last_name` | string | No | Last name |
| `phone` | string | No | Phone number |
| `address` | string | No | Address |

#### User Roles
- `super_admin`: Platform administrator
- `tenant_admin`: Tenant administrator
- `regular_user`: Regular tenant user

#### Response (201 Created)
```json
{
    "message": "User created successfully. Please log in."
}
```

### List Users
Get paginated list of tenant users.

**Endpoint:** `GET /api/users/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Request
```http
GET http://abccorp.localhost:8000/api/users/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

#### Response (200 OK)
```json
{
    "count": 2,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": 1,
            "username": "admin@abccorp.com",
            "email": "admin@abccorp.com",
            "first_name": "",
            "last_name": "",
            "phone": "",
            "address": ""
        },
        {
            "id": 2,
            "username": "john_doe",
            "email": "john@abccorp.com",
            "first_name": "John",
            "last_name": "Doe",
            "phone": "+1234567890",
            "address": "123 Main St, City, State"
        }
    ]
}
```

### Get User Details
Get specific user details.

**Endpoint:** `GET /api/users/{id}/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Request
```http
GET http://abccorp.localhost:8000/api/users/1/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### Update User
Update user information.

**Endpoint:** `PUT /api/users/{id}/` or `PATCH /api/users/{id}/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Request
```http
PATCH http://abccorp.localhost:8000/api/users/2/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
    "phone": "+1987654321",
    "address": "456 Oak Ave, New City, State"
}
```

### Delete User
Delete a user (Admin only).

**Endpoint:** `DELETE /api/users/{id}/`  
**Authentication:** Required (Admin)  
**Domain:** Tenant domain

---

## 📦 Product Management

### Create Product
Add a new product to tenant inventory.

**Endpoint:** `POST /api/products/`  
**Authentication:** Required (Admin/Tenant Admin)  
**Domain:** Tenant domain

#### Request
```http
POST http://abccorp.localhost:8000/api/products/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
    "name": "Gaming Laptop",
    "description": "High-performance gaming laptop with RTX 4080",
    "price": "1299.99",
    "stock_quantity": 25,
    "category": "Electronics",
    "sku": "LAPTOP-001"
}
```

#### Request Parameters
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Product name |
| `description` | string | No | Product description |
| `price` | decimal | Yes | Product price |
| `stock_quantity` | integer | Yes | Available stock |
| `category` | string | No | Product category |
| `sku` | string | No | Stock keeping unit |

#### Response (201 Created)
```json
{
    "id": 1,
    "name": "Gaming Laptop",
    "description": "High-performance gaming laptop with RTX 4080",
    "price": "1299.99",
    "stock": 25,
    "category": "Electronics",
    "sku": "LAPTOP-001",
    "created_at": "2025-06-22T10:18:57.672930Z",
    "updated_at": "2025-06-22T10:18:57.672942Z"
}
```

### List Products
Get paginated list of tenant products.

**Endpoint:** `GET /api/products/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Query Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | integer | Page number |
| `search` | string | Search in name/description |
| `category` | string | Filter by category |
| `ordering` | string | Sort by field (`name`, `price`, `-created_at`) |

#### Request
```http
GET http://abccorp.localhost:8000/api/products/?search=laptop&ordering=-created_at
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

#### Response (200 OK)
```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": 1,
            "name": "Gaming Laptop",
            "description": "High-performance gaming laptop with RTX 4080",
            "price": "1299.99",
            "stock": 25,
            "category": "Electronics",
            "sku": "LAPTOP-001",
            "created_at": "2025-06-22T10:18:57.672930Z",
            "updated_at": "2025-06-22T10:18:57.672942Z"
        }
    ]
}
```

### Update Product
Update product information.

**Endpoint:** `PUT /api/products/{id}/` or `PATCH /api/products/{id}/`  
**Authentication:** Required (Admin/Tenant Admin)  
**Domain:** Tenant domain

#### Request
```http
PATCH http://abccorp.localhost:8000/api/products/1/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
    "price": "1199.99",
    "stock_quantity": 30
}
```

### Delete Product
Delete a product.

**Endpoint:** `DELETE /api/products/{id}/`  
**Authentication:** Required (Admin/Tenant Admin)  
**Domain:** Tenant domain

---

## 📋 Order Management

### Create Order
Create a new order with multiple items.

**Endpoint:** `POST /api/orders/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Request
```http
POST http://abccorp.localhost:8000/api/orders/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
    "items": [
        {
            "product": 1,
            "quantity": 2
        },
        {
            "product": 2,
            "quantity": 1
        }
    ],
    "shipping_address": "123 Main St, City, State, 12345"
}
```

#### Request Parameters
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `items` | array | Yes | List of order items |
| `items[].product` | integer | Yes | Product ID |
| `items[].quantity` | integer | Yes | Quantity ordered |
| `shipping_address` | string | No | Shipping address |

#### Response (201 Created)
```json
{
    "id": 1,
    "user": 2,
    "items": [
        {
            "id": 1,
            "product": {
                "id": 1,
                "name": "Gaming Laptop",
                "price": "1299.99"
            },
            "quantity": 2,
            "price": "1299.99"
        }
    ],
    "total_amount": "2599.98",
    "status": "pending",
    "created_at": "2025-06-22T11:30:00.000000Z",
    "updated_at": "2025-06-22T11:30:00.000000Z"
}
```

### List Orders
Get paginated list of orders.

**Endpoint:** `GET /api/orders/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Query Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | integer | Page number |
| `status` | string | Filter by status |
| `ordering` | string | Sort by field (`-created_at`, `total_amount`) |

#### Request
```http
GET http://abccorp.localhost:8000/api/orders/?status=pending&ordering=-created_at
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### Update Order Status
Update order status (Admin/Tenant Admin only).

**Endpoint:** `PATCH /api/orders/{id}/update_status/`  
**Authentication:** Required (Admin/Tenant Admin)  
**Domain:** Tenant domain

#### Request
```http
PATCH http://abccorp.localhost:8000/api/orders/1/update_status/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
    "status": "shipped"
}
```

#### Order Statuses
- `pending`: Order placed, awaiting processing
- `processing`: Order being prepared
- `shipped`: Order shipped to customer
- `delivered`: Order delivered successfully
- `cancelled`: Order cancelled

---

## 📊 Dashboard Analytics

### Tenant Statistics
Get comprehensive tenant statistics (Admin/Tenant Admin only).

**Endpoint:** `GET /api/dashboard/tenant_stats/`  
**Authentication:** Required (Admin/Tenant Admin)  
**Domain:** Tenant domain

#### Request
```http
GET http://abccorp.localhost:8000/api/dashboard/tenant_stats/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

#### Response (200 OK)
```json
{
    "total_users": 5,
    "total_products": 12,
    "total_orders": 8,
    "revenue": 15299.92,
    "recent_orders": [
        {
            "id": 8,
            "user": {
                "id": 3,
                "username": "jane_doe",
                "email": "jane@abccorp.com"
            },
            "total_amount": "599.99",
            "status": "pending",
            "created_at": "2025-06-22T11:30:00.000000Z"
        }
    ],
    "low_stock_products": [
        {
            "id": 3,
            "name": "Wireless Mouse",
            "description": "Ergonomic wireless mouse",
            "price": "29.99",
            "stock": 2,
            "created_at": "2025-06-22T09:15:00.000000Z",
            "updated_at": "2025-06-22T11:20:00.000000Z"
        }
    ]
}
```

### User Statistics
Get user-specific statistics.

**Endpoint:** `GET /api/dashboard/user_stats/`  
**Authentication:** Required  
**Domain:** Tenant domain

#### Request
```http
GET http://abccorp.localhost:8000/api/dashboard/user_stats/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

#### Response (200 OK)
```json
{
    "total_orders": 3,
    "total_spent": 3899.97,
    "recent_orders": [
        {
            "id": 5,
            "total_amount": "1299.99",
            "status": "delivered",
            "created_at": "2025-06-20T14:30:00.000000Z"
        }
    ]
}
```

### Admin Statistics
Get platform-wide statistics (Super Admin only).

**Endpoint:** `GET /api/dashboard/admin_stats/`  
**Authentication:** Required (Super Admin)  
**Domain:** Platform domain

#### Request
```http
GET http://localhost:8000/api/dashboard/admin_stats/
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

#### Response (200 OK)
```json
{
    "total_tenants": 5,
    "active_tenants": 4,
    "total_users": 47,
    "total_revenue": 125499.85,
    "recent_tenants": [
        {
            "id": 5,
            "name": "XYZ Corp",
            "schema_name": "xyz_corp",
            "created_on": "2025-06-22T08:00:00.000000Z",
            "on_trial": true
        }
    ]
}
```

---

## ❌ Error Handling

### Standard Error Response Format
```json
{
    "error": "Error message description",
    "code": "error_code",
    "details": {
        "field": ["Field-specific error message"]
    }
}
```

### Common HTTP Status Codes
- **200 OK**: Request successful
- **201 Created**: Resource created successfully
- **400 Bad Request**: Invalid request data
- **401 Unauthorized**: Authentication required
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server error

### Authentication Errors
```json
{
    "detail": "Given token not valid for any token type",
    "code": "token_not_valid",
    "messages": [
        {
            "token_class": "AccessToken",
            "token_type": "access",
            "message": "Token is invalid or expired"
        }
    ]
}
```

### Validation Errors
```json
{
    "error": "Validation failed",
    "details": {
        "email": ["This field is required."],
        "password": ["This password is too short. It must contain at least 8 characters."]
    }
}
```

---

## 🚦 Rate Limiting

Rate limiting is implemented to prevent abuse:
- **Anonymous users**: 100 requests per hour
- **Authenticated users**: 1000 requests per hour
- **Admin users**: 5000 requests per hour

### Rate Limit Headers
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

---

## 📄 Pagination

All list endpoints support pagination with the following parameters:

### Query Parameters
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 10, max: 100)

### Response Format
```json
{
    "count": 50,
    "next": "http://abccorp.localhost:8000/api/products/?page=3",
    "previous": "http://abccorp.localhost:8000/api/products/?page=1",
    "results": [...]
}
```

---

## 🔍 Filtering and Searching

### Search
Most list endpoints support search via the `search` parameter:
```http
GET /api/products/?search=laptop
GET /api/users/?search=john
```

### Filtering
Filter by specific fields:
```http
GET /api/products/?category=Electronics
GET /api/orders/?status=pending
```

### Ordering
Sort results using the `ordering` parameter:
```http
GET /api/products/?ordering=-created_at
GET /api/orders/?ordering=total_amount
```

Use `-` prefix for descending order.

---

## 🧪 Testing Examples

### Complete Workflow Test
```bash
# 1. Create tenant
curl -X POST http://localhost:8000/api/tenants/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Company",
    "domain": "testco.localhost",
    "admin_email": "admin@testco.com",
    "admin_password": "testpass123"
  }'

# 2. Login
TOKEN=$(curl -s -X POST http://testco.localhost:8000/api/jwt/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin@testco.com","password":"testpass123"}' \
  | jq -r '.access')

# 3. Create product
curl -X POST http://testco.localhost:8000/api/products/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Product",
    "price": "99.99",
    "stock_quantity": 10
  }'

# 4. Get dashboard stats
curl -X GET http://testco.localhost:8000/api/dashboard/tenant_stats/ \
  -H "Authorization: Bearer $TOKEN"
```

---

## 📚 Additional Resources

- **Swagger UI**: Available at `http://{domain}/swagger/`
- **ReDoc**: Available at `http://{domain}/redoc/`
- **Django Admin**: Available at `http://{domain}/admin/` (for admins)

For more information, refer to the main README.md file. 