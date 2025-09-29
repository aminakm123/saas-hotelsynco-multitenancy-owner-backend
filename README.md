# Django Multi-Tenant SaaS Platform

A production-ready Django-based multi-tenant SaaS platform where each tenant gets their own isolated database schema with users, products, orders, and complete business management functionality.

## 🚀 Features

### ✅ **Multi-Tenancy**
- **Automatic Schema Isolation**: Each tenant gets their own PostgreSQL schema
- **Self-Service Tenant Signup**: Companies can register themselves via API
- **Domain-Based Routing**: Each tenant accessed via their own subdomain
- **Zero Data Leakage**: Complete isolation between tenants

### ✅ **Authentication & Authorization**
- **JWT Authentication**: Secure token-based authentication
- **Role-Based Access Control**: Super Admin, Tenant Admin, Regular User
- **Tenant-Specific Users**: Users belong to specific tenants only

### ✅ **Business Management APIs**
- **User Management**: CRUD operations for tenant users
- **Product Management**: Inventory management with stock tracking
- **Order Management**: Complete order lifecycle with status updates
- **Dashboard Analytics**: Real-time statistics and insights

### ✅ **Developer Experience**
- **Swagger UI**: Interactive API documentation at `/swagger/`
- **RESTful APIs**: Standard REST endpoints with pagination
- **Comprehensive Error Handling**: Detailed error responses

## 🏗️ Architecture

```
PostgreSQL Database (saas_platform)
├── public schema (Platform Management)
│   ├── tenants_client (Tenant Information)
│   ├── tenants_domain (Domain Routing)
│   └── Django system tables
├── tenant_schema_1 (Tenant 1 Data)
│   ├── common_user (Tenant Users)
│   ├── common_product (Products)
│   ├── common_order (Orders)
│   └── common_orderitem (Order Items)
└── tenant_schema_2 (Tenant 2 Data)
    ├── Completely isolated data
    └── Same table structure
```

## 🛠️ Setup Instructions

### 1. Environment Setup
```bash
# Clone and navigate to project
git clone <your-repo>
cd multitenancy

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Configuration
Create a `.env` file in the project root:
```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=*

# PostgreSQL Configuration
DB_NAME=saas_platform
DB_USER=your_postgres_user
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
```

### 3. Database Setup
```bash
# Apply shared migrations (creates tenant infrastructure)
python manage.py migrate_schemas --shared

# Create public tenant for platform access
python manage.py shell -c "
from tenants.models import Client, Domain
from datetime import date

# Create public tenant
public_tenant = Client.objects.create(
    schema_name='public',
    name='Public',
    paid_until=date(2025, 12, 31),
    on_trial=False
)

# Create domain for localhost
Domain.objects.create(
    domain='localhost',
    tenant=public_tenant,
    is_primary=True
)

print('Public tenant created successfully!')
"
```

### 4. Start the Server
```bash
python manage.py runserver
```

## 📚 API Documentation

### 🏢 **Tenant Management**

#### Create New Tenant
```http
POST http://localhost:8000/api/tenants/signup/
Content-Type: application/json

{
    "name": "ABC Corporation",
    "domain": "abccorp.localhost",
    "admin_email": "admin@abccorp.com",
    "admin_password": "securepassword123"
}
```

**Response:**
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

### 🔐 **Authentication**

#### Login (Get JWT Tokens)
```http
POST http://abccorp.localhost:8000/api/jwt/login/
Content-Type: application/json

{
    "username": "admin@abccorp.com",
    "password": "securepassword123"
}
```

**Response:**
```json
{
    "refresh": "eyJhbGciOiJIUzI1NiIs...",
    "access": "eyJhbGciOiJIUzI1NiIs..."
}
```

#### Refresh Token
```http
POST http://abccorp.localhost:8000/api/jwt/refresh/
Content-Type: application/json

{
    "refresh": "eyJhbGciOiJIUzI1NiIs..."
}
```

### 👥 **User Management**

#### Create User (Tenant-Specific)
```http
POST http://abccorp.localhost:8000/api/users/signup/
Content-Type: application/json

{
    "username": "john_doe",
    "email": "john@abccorp.com",
    "password": "userpassword123",
    "role": "regular_user",
    "first_name": "John",
    "last_name": "Doe"
}
```

#### List Users (Protected)
```http
GET http://abccorp.localhost:8000/api/users/
Authorization: Bearer <access_token>
```

**Response:**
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
            "phone": "",
            "address": ""
        }
    ]
}
```

### 📦 **Product Management**

#### Create Product
```http
POST http://abccorp.localhost:8000/api/products/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "name": "Gaming Laptop",
    "description": "High-performance gaming laptop",
    "price": "1299.99",
    "stock_quantity": 25,
    "category": "Electronics"
}
```

#### List Products
```http
GET http://abccorp.localhost:8000/api/products/
Authorization: Bearer <access_token>
```

### 📋 **Order Management**

#### Create Order
```http
POST http://abccorp.localhost:8000/api/orders/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "items": [
        {
            "product": 1,
            "quantity": 2
        }
    ]
}
```

#### Update Order Status (Admin Only)
```http
PATCH http://abccorp.localhost:8000/api/orders/1/update_status/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "status": "shipped"
}
```

### 📊 **Dashboard Analytics**

#### Tenant Statistics (Admin/Tenant Admin Only)
```http
GET http://abccorp.localhost:8000/api/dashboard/tenant_stats/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
    "total_users": 2,
    "total_products": 1,
    "total_orders": 0,
    "revenue": 0,
    "recent_orders": [],
    "low_stock_products": [
        {
            "id": 1,
            "name": "Gaming Laptop",
            "description": "High-performance gaming laptop",
            "price": "1299.99",
            "stock": 5,
            "created_at": "2025-06-22T10:18:57.672930Z",
            "updated_at": "2025-06-22T10:18:57.672942Z"
        }
    ]
}
```

#### User Statistics (All Authenticated Users)
```http
GET http://abccorp.localhost:8000/api/dashboard/user_stats/
Authorization: Bearer <access_token>
```

## 🔧 User Roles & Permissions

### **Super Admin** (Platform Level)
- Manage all tenants
- Access to admin panel
- Platform-wide statistics

### **Tenant Admin** (Tenant Level)
- Manage tenant users
- Full CRUD on products and orders
- Access to tenant dashboard
- Update order statuses

### **Regular User** (Tenant Level)
- View products
- Create orders
- View own order history
- Limited dashboard access

## 🌐 Multi-Domain Setup

### Development (localhost)
- Platform: `http://localhost:8000`
- Tenant 1: `http://tenant1.localhost:8000`
- Tenant 2: `http://tenant2.localhost:8000`

### Production
Update your DNS to point subdomains to your server:
- Platform: `https://yourplatform.com`
- Tenant 1: `https://tenant1.yourplatform.com`
- Tenant 2: `https://tenant2.yourplatform.com`

## 📖 Interactive Documentation

Visit any tenant domain's swagger documentation:
- `http://localhost:8000/swagger/` (Platform)
- `http://abccorp.localhost:8000/swagger/` (Tenant)

## 🧪 Testing the Platform

### 1. Create a Tenant
```bash
curl -X POST http://localhost:8000/api/tenants/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Company",
    "domain": "testco.localhost",
    "admin_email": "admin@testco.com",
    "admin_password": "testpass123"
  }'
```

### 2. Login to Tenant
```bash
curl -X POST http://testco.localhost:8000/api/jwt/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin@testco.com",
    "password": "testpass123"
  }'
```

### 3. Test Protected Endpoint
```bash
# Use the access token from login response
curl -X GET http://testco.localhost:8000/api/dashboard/tenant_stats/ \
  -H "Authorization: Bearer <your_access_token>"
```

## 🚀 Deployment Considerations

### Database
- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Enable connection pooling
- Set up automated backups

### Security
- Use strong SECRET_KEY in production
- Set DEBUG=False
- Configure ALLOWED_HOSTS properly
- Use HTTPS in production

### Scalability
- Each tenant schema scales independently
- Consider read replicas for analytics
- Implement caching (Redis) for frequently accessed data

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

---

**Built with Django, Django REST Framework, and django-tenants**