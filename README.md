# 🦆 Duck Duck Shop Backend

A scalable e-commerce backend built with Django REST Framework, PostgreSQL, Docker, Celery, Redis, JWT Authentication, and Pytest.

The goal of this project is to build a real-world shopping platform where customers can browse and purchase products, vendors can manage their products, and staff/admins can manage the platform.

## 📌 Project Overview

Duck Duck Shop is an e-commerce backend that supports three main types of users:

- **Customer** — Can browse products, manage addresses, add products to cart, place orders, write reviews, etc.
- **Vendor** — Can register as a seller, submit business information, manage products and inventory after verification.
- **Staff/Admin** — Can manage users, vendors, products, orders and other platform operations.

The backend is implemented as a REST API, so it can be used by:
- Web applications
- Mobile applications
- Admin dashboards
- Other services

## 🏗️ High-Level Architecture

```text
                        ┌──────────────────────┐
                        │      Frontend        │
                        │ Web / Mobile / Admin │
                        └──────────┬───────────┘
                                   │
                                   │ HTTP / REST API
                                   ▼
                        ┌──────────────────────┐
                        │       Nginx          │
                        │    Reverse Proxy     │
                        └──────────┬───────────┘
                                   │
                                   ▼
                  ┌──────────────────────────────┐
                  │       Django / DRF           │
                  │                              │
                  │  ┌────────────────────────┐  │
                  │  │ Authentication / Users │  │
                  │  └────────────────────────┘  │
                  │                              │
                  │  ┌────────────────────────┐  │
                  │  │ Products / Categories  │  │
                  │  └────────────────────────┘  │
                  │                              │
                  │  ┌────────────────────────┐  │
                  │  │ Cart / Wishlist        │  │
                  │  └────────────────────────┘  │
                  │                              │
                  │  ┌────────────────────────┐  │
                  │  │ Orders / Payments      │  │
                  │  └────────────────────────┘  │
                  │                              │
                  │  ┌────────────────────────┐  │
                  │  │ Reviews / Ratings      │  │
                  │  └────────────────────────┘  │
                  └──────────────┬───────────────┘
                                 │
              ┌──────────────────┼───────────────────┐
              │                  │                   │
              ▼                  ▼                   ▼
       ┌────────────┐     ┌────────────┐      ┌────────────┐
       │ PostgreSQL │     │   Redis    │      │   Celery   │
       │  Database  │     │   Cache    │◄────►│  Workers   │
       └────────────┘     └────────────┘      └────────────┘
```

## 🧱 Technology Stack

**Backend**
- Python
- Django
- Django REST Framework

**Database**
- PostgreSQL

**Authentication**
- JWT (JSON Web Tokens)
- djangorestframework-simplejwt

**Caching & Background Tasks**
- Redis (Cache & Message Broker)
- Celery (Background Task Workers)

**Containerization**
- Docker
- Docker Compose

**Testing**
- Pytest
- Pytest-Django
- DRF APIClient

**Web Server / Reverse Proxy**
- Nginx

## 📂 Project Structure

```text
shophub-backend/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── users/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── permissions.py
│   ├── urls.py
│   ├── utils.py
│   ├── tasks.py
│   ├── admin.py
│   │
│   └── tests/
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_customer_signup.py
│       ├── test_vendor_signup.py
│       ├── test_profile.py
│       ├── test_address.py
│       └── test_password.py
│
├── products/
├── cart/
├── orders/
├── reviews/
├── payments/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
├── .gitignore
├── .env.example
├── manage.py
└── README.md
```

## 👥 User Architecture

The project uses a custom user model based on Django's `AbstractUser`. Instead of creating completely different authentication models for customers, vendors and staff, the system uses one main user model.

```text
                     CustomUser
                         │
          ┌──────────────┼──────────────┐
          │              │              │
          ▼              ▼              ▼
      Customer        Vendor          Staff
          │              │              │
          ▼              ▼              ▼
 CustomerProfile    VendorProfile    StaffProfile
```

This makes authentication easier because all users can use the same login system.

## 🔐 Authentication System

The authentication system uses JWT.

**Main authentication endpoints:**
- `POST /api/user/signup/`
- `POST /api/vendor/signup/`
- `POST /api/login/`
- `POST /api/token/refresh/`
- `POST /api/verify-otp/`
- `POST /api/resend-otp/`
- `POST /api/logout/`

### 👤 Customer Signup

Customer signup accepts information such as `first_name`, `last_name`, `email`, `password`, `confirm_password`, and `phone_number`.

**The signup flow:**
```text
Customer
   │ POST /api/user/signup/
   ▼
CustomerSignup View
   │
   ▼
CustomerSignupSerializer (Validates email, passwords, phone)
   │
   ▼
Create CustomUser & CustomerProfile
   │
   ▼
Generate OTP ──> Store in cache ──> Send verification email
```
*Passwords are never stored as plain text. Django hashes passwords before storing them.*

### 🏪 Vendor Signup

Vendors require additional information because they are sellers (e.g., GST number, business category, business address). After signup, the vendor is not immediately allowed to sell products.

**Vendor Verification Flow:**
```text
Vendor Signup ──> VendorProfile created ──> verification_status = PENDING
                                                 │
                                                 ▼
                                         Admin reviews vendor
                                                 │
                                         ┌───────┴───────┐
                                         ▼               ▼
                                     APPROVED         REJECTED
                                         │
                                         ▼
                                   Vendor can sell
```

### 🛡️ Permissions

The project uses custom DRF permissions (`IsVendor`, `IsVerifiedVendor`, `IsOwner`, `IsAdmin`, `IsCustomer`). Being a vendor alone is not enough; the vendor must also be verified to manage products.

### 🔑 JWT Authentication Flow

When a user logs in, the system verifies credentials and generates an **Access Token** and **Refresh Token**. The client uses the access token via `Authorization: Bearer <access_token>`. When it expires, the refresh token is used at `/api/token/refresh/` to get a new access token.

### 🚪 Logout

ShopHub uses JWT blacklist functionality for logout. A `POST /api/logout/` request blacklists the refresh token so it cannot be used again. Expired blacklist records can be cleaned using `python manage.py flushexpiredtokens`.

### 📧 OTP Verification & Resend

OTP is used for account verification. The OTP is generated, stored in Redis, and sent via email. The user verifies via `POST /api/verify-otp/`. If the OTP is not received, `POST /api/resend-otp/` generates and sends a new one.

### 🔒 Password Management

- **Change Password:** `POST /api/change-password/` (Requires old password, user must be logged in).
- **Forgot Password:** `POST /api/forgot-password/` (Sends OTP/reset token to email).
- **Reset Password:** `POST /api/reset-password/` (Verifies OTP and sets new password).

### 👤 User Profile

Authenticated users can access and update their profile via `GET`, `PUT`, or `PATCH` on `/api/profile/`.

### 🏠 Address Management

Users can maintain multiple addresses (Home, Office, Other).
Endpoints:
- `GET /api/addresses/`
- `POST /api/addresses/`
- `GET /api/addresses/<id>/`
- `PUT /api/addresses/<id>/`
- `PATCH /api/addresses/<id>/`
- `DELETE /api/addresses/<id>/`

*Users can only access their own addresses.*

---

## 📦 Core Systems

### 🛍️ Product Architecture
The product system allows verified vendors to sell products. Products include Category, Price, Stock, Description, and Images. Only verified vendors can create/manage products. Customers can only view them.

### 🗂️ Category System
Products belong to categories (e.g., Electronics -> Mobile, Laptop; Clothing -> Men's, Women's) to make browsing and filtering easier.

### 🛒 Cart System
Each customer has a shopping cart that calculates item price, quantity, subtotal, and total. The cart verifies product availability before checkout.

### ❤️ Wishlist
Customers can save products for later.

### 📦 Order System
When a customer checks out, an order is created containing Order Items, Shipping Address, Total Amount, and Payment Status. Possible statuses: `PENDING`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`.

### 💳 Payment Architecture
The payment system is separated from the order system. Keeping payment information separate (with statuses like `SUCCESS`, `FAILED`, `PENDING`) makes the system easier to maintain.

### ⭐ Review System
Customers can review products with a rating, comment, and timestamps. A business rule can require a customer to have purchased a product before reviewing it.

---

## ⚡ Infrastructure

### Redis
Used for temporary and fast-access data such as OTPs, caching, Celery message broker, and rate limiting.

### 🔄 Celery
Slow operations (like sending emails) are handled asynchronously. Instead of blocking the API response, a Celery task is created and executed by a background worker, keeping the API fast.

### 🐳 Docker Architecture
The application runs using Docker Compose, orchestrating the Django Web app, PostgreSQL Database, Redis Cache, and Celery Workers. Nginx can be placed in front for production deployment.

### 🐘 PostgreSQL
The main relational database storing persistent application data (Users, Profiles, Addresses, Products, Categories, Orders, Payments, Reviews).

---

## 🧪 Testing Architecture

The project uses **Pytest**, **Pytest-Django**, and **DRF APIClient**. Tests are separated by functionality (e.g., `test_auth.py`, `test_address.py`).

**Test Database:** Pytest-Django creates a separate temporary test database so real development data is untouched.
**Mocking:** External services (like email sending and OTP generation) are mocked using `@patch` to ensure tests run quickly and reliably without sending real emails.

---

## 🔐 Security & Environment Variables

Security considerations include password hashing, JWT auth, refresh token blacklisting, role-based permissions, ownership checks, OTP expiration, and serializer-level validation.

Sensitive configuration is kept out of source control using a `.env` file (e.g., `SECRET_KEY`, `POSTGRES_PASSWORD`, `EMAIL_HOST_PASSWORD`). A `.env.example` file is provided for reference.

---

## 🔄 User Journeys

### 🛒 Typical Customer Journey
1. Signup -> 2. Receive OTP -> 3. Verify account -> 4. Login -> 5. Receive JWT -> 6. Browse products -> 7. Add product to cart -> 8. Manage address -> 9. Checkout -> 10. Make payment -> 11. Receive order -> 12. Review product

### 🏪 Typical Vendor Journey
1. Vendor signup -> 2. Submit GST/business information -> 3. Account created -> 4. Admin reviews vendor -> 5. Vendor approved -> 6. Vendor creates products -> 7. Vendor manages inventory -> 8. Customer purchases product -> 9. Vendor processes order -> 10. Product shipped

### 👨‍💼 Admin/Staff Journey
Staff/admin users manage users, verify vendors, moderate products/reviews, and monitor orders and payments using protected administrative endpoints.

---

## 🧠 Design Principles

- **Separation of Responsibilities:** Different apps handle different domains (`users`, `products`, `cart`, `orders`, etc.).
- **Validation:** Input validation via DRF serializers.
- **Permissions:** Access control via DRF permission classes.
- **Background Processing:** Slow operations via Celery.
- **Caching:** Temporary data in Redis.
- **Testing:** Comprehensive API tests using Pytest.

---

## 🛠️ Local Development

**1. Clone Repository**
```bash
git clone <repository-url>
cd shophub-backend
```

**2. Create Environment File**
```bash
cp .env.example .env
# Add your local configuration
```

**3. Start Docker Services**
```bash
docker compose up -d
```

**4. Run Migrations**
```bash
docker compose exec web python manage.py migrate
```

**5. Create Superuser**
```bash
docker compose exec web python manage.py createsuperuser
```

**6. Run Tests**
```bash
docker compose exec web pytest -v
```

---

## 📊 Project Status

### Completed
- [x] Custom User Model
- [x] Customer Signup
- [x] Vendor Signup
- [x] OTP Verification & Resend
- [x] JWT Login, Refresh, Logout / Blacklisting
- [x] User Profile
- [x] Address CRUD
- [x] Change, Forgot, Reset Password
- [x] Customer/Vendor Permissions
- [x] User Application Tests
- [x] Docker Development Environment
- [x] PostgreSQL, Redis, Celery setup

### In Progress
- [ ] Product & Category Management
- [ ] Inventory
- [ ] Cart & Wishlist
- [ ] Orders & Payments
- [ ] Reviews
- [ ] Admin Management
- [ ] API Documentation
- [ ] Production Deployment

---

## 📈 Future Improvements
- Product image management
- Advanced product filtering, search, pagination, and sorting
- Coupon and discount system
- Inventory reservation
- Payment gateway integration
- Order tracking and email notifications
- Rate limiting
- Swagger/OpenAPI documentation
- Product recommendation system
- Vendor and Admin dashboards
- Monitoring, logging, and CI/CD pipeline
- Cloud deployment

---

## 🎯 Project Goal

The main goal of Duck Duck Shop is to demonstrate the development of a real-world, modular e-commerce backend rather than a simple CRUD application. The project focuses on REST API design, authentication, authorization, database relationships, role-based access control, asynchronous processing, Dockerized development, and automated testing.

---

## 👨‍💻 Author

**Sk Rakibul Islam**  
Backend Developer / CSE Student  

**Technologies:** Python, Django, Django REST Framework, PostgreSQL, Redis, Celery, Docker, Pytest.

## 📜 License

This project is developed for educational and portfolio purposes.
