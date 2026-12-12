# Duck Duck Shop — Current Architecture & Next-Phase Planning

This document captures everything implemented so far, the exact project structure and API surface, and the design blueprint for **Cart**, **Orders**, **Payments**, and **React/JS Frontend** integration.

---

## 1. What Is Completed So Far

### Infrastructure & Core Config (`config/`, `Dockerfile`, `docker-compose.yml`)
- **Framework:** Django `6.1` + Django REST Framework `3.18.0` (`JWTAuthentication`, `SessionAuthentication`, default `IsAuthenticated`).
- **Database:** PostgreSQL (`psycopg2-binary`) configured via `.env`.
- **Caching & Async Jobs:** Redis (`redis:6379/1` for OTP cache, `redis:6379/0` for Celery broker/backend) + Celery worker for asynchronous emails.
- **Auth Tokens:** `djangorestframework-simplejwt` (`5m` access token, `1d` refresh token, `BLACKLIST_AFTER_ROTATION=True`, custom token claims: `email`, `is_customer`, `is_vendor`).
- **Containers:** Docker & Docker Compose (`db`, `redis`, `web` with Gunicorn, `celery` worker).

### Implemented Apps

| App | Status | Summary |
|---|---|---|
| `users` | ~85% complete | Registration (Customer & Vendor), JWT login/refresh/logout, OTP email verification, password change/forgot/reset, customer profile, address CRUD, custom permissions (`IsCustomer`, `IsEmailVerified`, `IsVendor`, `IsVerifiedVendor`), 40 pytest tests (see `KNOWN_ISSUES.md` for minor test/validation fixes). |
| `products` | ~85% complete | Categories, SubCategories (`allowed_attributes`), Vendor CRUD for Products, ProductImages, ProductAttributeValues, and ProductVariants (soft-delete + option ownership validation), plus Public Storefront list/search/filter & product detail endpoints. |
| `cart`, `orders`, `payments`, `wishlist`, `reviews`, `coupons`, `categories`, `notifications`, `core` | Scaffolded (0%) | Initial Django app folders exist; not yet wired into `INSTALLED_APPS` or `config/urls.py`. |

---

## 2. Complete Current Project Structure

### Directory Layout
```text
E-commerce-backend/
├── config/
│   ├── settings.py          # Installed apps: users, products; JWT, Redis, Celery, PostgreSQL
│   ├── urls.py              # Includes users.urls & products.urls + DEBUG media serving
│   ├── celery.py
│   ├── wsgi.py / asgi.py
├── users/
│   ├── models.py            # CustomUser, CustomerProfile, VendorProfile, UserAddress
│   ├── serializers.py       # Signup, JWT claims, CustomerProfile, Address, Password flows
│   ├── views.py             # Auth, OTP, Profile, Addresses, Password endpoints
│   ├── permissions.py       # IsCustomer, IsEmailVerified, IsVendor, IsVerifiedVendor
│   ├── tasks.py             # Celery email tasks
│   ├── utils.py             # generate_otp (5-min Redis TTL), generate_token
│   ├── urls.py              # 13 auth/user endpoints
│   └── tests/               # 40 pytest tests (test_auth, test_address, test_profile, etc.)
├── products/
│   ├── models.py            # Category, SubCategory, Product, ProductImage,
│   │                        # VariantAttribute, ProductAttributeValue, ProductVariant
│   ├── serializers.py       # Taxonomy, Vendor CRUD & Public Storefront serializers
│   ├── views.py             # Public catalog + Vendor-scoped management views
│   ├── urls.py              # 11 product/taxonomy endpoints
│   ├── admin.py             # Registered all 7 product models
│   └── migrations/          # 0001 through 0007
├── cart/                    # [Next] Shopping cart & line items
├── orders/                  # [Next] Checkout, order items, status tracking
├── payments/                # [Next] Payment records, gateway intents & verification
├── wishlist/                # [Planned] Saved products/variants
├── reviews/                 # [Planned] Product ratings & reviews
├── coupons/                 # [Planned] Discount codes
├── notifications/           # [Planned] Order/vendor notification logs
├── core/                    # [Planned] Shared utilities/pagination/mixins
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── KNOWN_ISSUES.md
└── README.md
```

### Current Data Model Relationships
```text
CustomUser (email login, is_customer, is_vendor, is_verify)
 ├── 1:1 ── CustomerProfile (dob, gender)
 ├── 1:1 ── VendorProfile (business_name, gst_number, business_category, address_proof, verification_status)
 ├── 1:N ── UserAddress (full_name, phone_number, address_line1/2, city, state, postal_code, country, is_default)
 └── 1:N ── Product (vendor)

Category
 └── 1:N ── SubCategory (allowed_attributes M2M ── VariantAttribute)
              └── 1:N ── Product (name, description, price, is_active)
                           ├── 1:N ── ProductImage (image, is_primary, position)
                           ├── 1:N ── ProductAttributeValue (attribute ── VariantAttribute, value)
                           └── 1:N ── ProductVariant (sku, price, stock, is_active, options M2M ── ProductAttributeValue)
```

### Current API Endpoints Reference

#### Users & Auth (`users/urls.py`)
| Method | Path | View | Permission | Purpose |
|---|---|---|---|---|
| `POST` | `/api/user/signup/` | `CustomerSignUp` | `AllowAny` | Create customer + `CustomerProfile` + send OTP |
| `POST` | `/api/vendor/signup/` | `VendorSignUp` | `AllowAny` | Create vendor (`is_customer=True`, `is_vendor=True`) + `VendorProfile` (`PENDING`) |
| `POST` | `/api/login/` | `CustomTokenObtainPairView` | `AllowAny` | Obtain JWT `access` & `refresh` tokens |
| `POST` | `/api/token/refresh/` | `TokenRefreshView` | `AllowAny` | Refresh `access` token |
| `POST` | `/api/logout/` | `TokenBlacklistView` | `AllowAny` | Blacklist `refresh` token |
| `POST` | `/api/verify-otp/` | `VerifyUserView` | `AllowAny` | Verify 6-digit Redis OTP (`is_verify=True`) |
| `POST` | `/api/resend-otp/` | `ResendOTPView` | `AllowAny` | Re-send 5-min OTP email |
| `GET, PUT, PATCH` | `/api/customer-profile/` | `CustomerProfileView` | `IsCustomer` | Read/update customer user & profile (`not is_vendor`) |
| `GET, POST` | `/api/addresses/` | `UserAddressListCreateView` | `IsAuthenticated` | List/create user shipping addresses |
| `GET, PUT, PATCH, DELETE` | `/api/addresses/<pk>/` | `UserAddressDetailView` | `IsAuthenticated` | Manage single user address |
| `PUT` | `/api/change-password/` | `UserPasswordChange` | `IsAuthenticated` | Change password while logged in |
| `POST` | `/api/forgot-password/` | `ForgetPasswordView` | `AllowAny` | Send password reset OTP |
| `POST` | `/api/reset-password/` | `ResetPasswordView` | `AllowAny` | Verify OTP & set new password |

#### Products & Storefront (`products/urls.py`)
| Method | Path | View | Permission | Purpose |
|---|---|---|---|---|
| `GET` | `/api/categories/` | `CategoryListView` | `AllowAny` | Active categories (`?search=`) |
| `GET` | `/api/subcategories/` | `SubCategoryListView` | `AllowAny` | Active subcategories (`?category=`, `?search=`) |
| `GET` | `/api/store/products/` | `PublicProductListView` | `AllowAny` | Public storefront list (`?category=`, `?subcategory=`, `?search=`) |
| `GET` | `/api/store/products/<pk>/` | `PublicProductDetailView` | `AllowAny` | Public product detail with images & active variants |
| `GET, POST` | `/api/products/` | `ProductListView` | `IsVendor` | List/create vendor's own products |
| `GET, PUT, PATCH, DELETE` | `/api/products/<pk>/` | `ProductDetailView` | `IsVendor` | Manage vendor product (soft-delete `is_active=False`) |
| `GET, POST` | `/api/products/<product_id>/images/` | `ProductImageListCreateView` | `IsVendor` | List/upload product images (auto `position`) |
| `GET, PUT, PATCH, DELETE` | `/api/product-images/<pk>/` | `ProductImageDetailView` | `IsVendor` | Manage single product image |
| `GET, POST` | `/api/products/<product_id>/variants/` | `ProductVariants` | `IsVendor` | List/create SKUs for a product |
| `GET, PUT, PATCH, DELETE` | `/api/product-variants/<pk>/` | `ProductVariantDetailView` | `IsVendor` | Update/soft-delete a variant |
| `GET, POST` | `/api/products/<product_id>/attribute-values/` | `ProductAttributeValueListCreateView` | `IsVendor` | List/create attribute values (validated against `allowed_attributes`) |
| `GET, PUT, PATCH, DELETE` | `/api/product-attribute-values/<pk>/` | `ProductAttributeValueDetailView` | `IsVendor` | Update/delete a single attribute value |

---

## 3. Design Blueprint: Cart, Orders & Payments

### End-to-End Purchase Flow
```text
Customer picks ProductVariant on /api/store/products/<id>/
  └── POST /api/cart/items/ (IsCustomer) ──► validates variant.is_active & stock >= qty
        └── POST /api/orders/checkout/ (IsCustomer + IsEmailVerified)
              ├── transaction.atomic() + select_for_update() on ProductVariant
              ├── Snapshot shipping address (from UserAddress) + item price & SKU
              ├── Deduct variant.stock & create Order (status=PENDING) + OrderItems
              └── Clear Cart
                    └── POST /api/payments/create/ & /api/payments/verify/
                          ├── Create Payment record linked to Order
                          └── On success: Payment.status=PAID, Order.status=CONFIRMED, send confirmation email
```

---

### A. Cart Design (`cart/`)
> Wire `"cart"` into `INSTALLED_APPS` and `config/urls.py`.

**Models (`cart/models.py`):**
- **`Cart`**
  - `user`: `OneToOneField(CustomUser, on_delete=CASCADE, related_name="cart")`
  - `created_at`, `updated_at`
- **`CartItem`**
  - `cart`: `ForeignKey(Cart, on_delete=CASCADE, related_name="items")`
  - `variant`: `ForeignKey(ProductVariant, on_delete=CASCADE, related_name="cart_items")`
  - `quantity`: `PositiveIntegerField(default=1)`
  - `added_at`: `DateTimeField(auto_now_add=True)`
  - `UniqueConstraint(fields=["cart", "variant"], name="unique_variant_per_cart")`

**Endpoints (`permission_classes = [IsCustomer]`):**
- `GET /api/cart/` — Auto-create/fetch user's cart; return items (`variant_id`, `product_id`, `product_name`, `sku`, `unit_price`, `stock`, `quantity`, `line_total`, `primary_image`) + `subtotal` + `total_items`.
- `POST /api/cart/items/` — Body: `{ "variant_id": 12, "quantity": 1 }`. Validate `variant.is_active`, parent `product.is_active`, and `new_quantity <= variant.stock`. If variant already exists in cart, increment quantity.
- `PATCH /api/cart/items/<pk>/` — Update `quantity` (if `0`, delete item or reject with `400`; otherwise check `<= variant.stock`). Scoped to `cart__user=request.user`.
- `DELETE /api/cart/items/<pk>/` — Remove item from cart.
- `DELETE /api/cart/clear/` — Delete all items in user's cart.

---

### B. Orders Design (`orders/`)
> Wire `"orders"` into `INSTALLED_APPS` and `config/urls.py`.

**Why snapshots matter:** Product names, variant prices, and user addresses can change or be deleted later. `Order` and `OrderItem` must **copy** those values at checkout time so historical receipts never change.

**Models (`orders/models.py`):**
- **`Order`**
  - `order_number`: `CharField(unique=True)` (e.g., UUID/short code like `DDS-20261206-XXXX`)
  - `user`: `ForeignKey(CustomUser, on_delete=PROTECT, related_name="orders")`
  - `status`: `TextChoices` (`PENDING`, `CONFIRMED`, `SHIPPED`, `DELIVERED`, `CANCELLED`)
  - `payment_status`: `TextChoices` (`UNPAID`, `PAID`, `FAILED`, `REFUNDED`)
  - `total_amount`: `DecimalField(max_digits=10, decimal_places=2)`
  - Shipping snapshot fields (copied from `UserAddress`): `shipping_full_name`, `shipping_phone`, `shipping_address_line1`, `shipping_address_line2`, `shipping_city`, `shipping_state`, `shipping_postal_code`, `shipping_country`
  - `created_at`, `updated_at`
- **`OrderItem`**
  - `order`: `ForeignKey(Order, on_delete=CASCADE, related_name="items")`
  - `variant`: `ForeignKey(ProductVariant, on_delete=PROTECT, related_name="order_items")`
  - `vendor`: `ForeignKey(CustomUser, on_delete=PROTECT, related_name="vendor_order_items")` *(allows vendors to see their own incoming orders later)*
  - `product_name`: `CharField(max_length=255)` (snapshot)
  - `variant_sku`: `CharField(max_length=100)` (snapshot)
  - `unit_price`: `DecimalField(max_digits=10, decimal_places=2)` (snapshot)
  - `quantity`: `PositiveIntegerField()`
  - `line_total`: `DecimalField(max_digits=10, decimal_places=2)`

**Endpoints:**
- `POST /api/orders/checkout/` (`permission_classes = [IsCustomer, IsEmailVerified]`):
  1. Receive `{ "address_id": <id> }` and verify `UserAddress.objects.get(id=address_id, user=request.user)`.
  2. Open `with transaction.atomic():`
  3. Fetch cart items; fail with `400` if cart is empty.
  4. Lock `ProductVariant` rows with `.select_for_update()` to prevent race-condition overselling.
  5. Re-verify `is_active` and `variant.stock >= item.quantity`, deduct `variant.stock`, create `Order` + `OrderItem`s, and clear `Cart`.
- `GET /api/orders/` (`IsCustomer`) — Customer order history (paginated).
- `GET /api/orders/<order_number>/` (`IsCustomer`) — Order detail with items.
- `POST /api/orders/<order_number>/cancel/` (`IsCustomer`) — Only allowed when `status` is `PENDING` (or before `SHIPPED`); restores `variant.stock` atomically.
- *(Vendor extension)* `GET /api/vendor/orders/` (`IsVendor`) — Lists `OrderItem`s where `vendor=request.user`.

---

### C. Payments Design (`payments/`)
> Wire `"payments"` into `INSTALLED_APPS` and `config/urls.py`.

**Model (`payments/models.py`):**
- **`Payment`**
  - `order`: `ForeignKey(Order, on_delete=CASCADE, related_name="payments")`
  - `user`: `ForeignKey(CustomUser, on_delete=PROTECT, related_name="payments")`
  - `provider`: `TextChoices` (`STRIPE`, `RAZORPAY`, `COD`, `MOCK`)
  - `amount`: `DecimalField(max_digits=10, decimal_places=2)`
  - `currency`: `CharField(max_length=10, default="USD")`
  - `transaction_id`: `CharField(max_length=255, unique=True, null=True, blank=True)`
  - `status`: `TextChoices` (`INITIATED`, `SUCCESS`, `FAILED`, `REFUNDED`)
  - `raw_response`: `JSONField(default=dict, blank=True)`
  - `created_at`, `updated_at`

**Endpoints:**
- `POST /api/payments/initiate/` (`IsCustomer`) — Accepts `order_number` + `provider`. Ensures `order.user == request.user` and `order.payment_status != "PAID"`. Creates a `Payment(status=INITIATED)` and returns a `client_secret` / payment session (or mock token during dev).
- `POST /api/payments/verify/` (or provider webhook `POST /api/payments/webhook/`, `AllowAny` with signature verification):
  - Inside `transaction.atomic()`: verify payment signature/status idempotently (if already `SUCCESS`, do nothing).
  - Mark `Payment.status = SUCCESS`, `Order.payment_status = PAID`, `Order.status = CONFIRMED`, and trigger a Celery confirmation email via `send_email_task`.
  - If payment fails and order is cancelled/expired, restore `ProductVariant.stock`.

---

## 4. Recommended Order to Hit 60–70% Backend Before React

1. **Quick Pre-Cart Fixes:** Fix `KNOWN_ISSUES.md` items (`test_profile.py`, `CustomerProfileSerializer.gender`, `IsVerifiedVendor` guard) + add `id` & `allowed_attributes` to `SubCategorySerializer`.
2. **Build `cart/`** + pytest tests.
3. **Build `orders/`** (with `IsEmailVerified` checkout + stock deduction) + pytest tests.
4. **Build `payments/`** (start with `MOCK` / Stripe-test or Razorpay-test flow) + pytest tests.
5. **Add OpenAPI / Swagger Docs (`drf-spectacular`)** so React integration and resume demos have live API docs at `/api/docs/`.
6. **Add CORS & Frontend Readiness (`django-cors-headers`)** right before starting React (~65–70% backend completion).

---

## 5. React + JavaScript Frontend Integration Plan (Phase 2)

### Backend Setup Needed Before Connecting React
1. Install `django-cors-headers`, add `"corsheaders"` to `INSTALLED_APPS`, put `CorsMiddleware` above `CommonMiddleware`, and configure `CORS_ALLOWED_ORIGINS = ["http://localhost:5173"]` (for Vite/React).
2. Enable global pagination (`PageNumberPagination`) in `REST_FRAMEWORK` in `config/settings.py`.
3. Install `drf-spectacular` so React developers (and interviewers) can inspect exact request/response schemas.

### React App Structure (`frontend/` — Vite + React + Tailwind)
```text
src/
├── api/
│   ├── axiosClient.js       # Base URL, attaches Authorization: Bearer <access>, auto-refreshes via /api/token/refresh/ on 401
│   ├── authApi.js           # signup, login, verifyOtp, logout, forgot/reset password
│   ├── productsApi.js       # categories, subcategories, store products, vendor CRUD
│   ├── cartApi.js           # cart fetch, add/update/remove item
│   └── ordersApi.js         # addresses, checkout, order history, payment verify
├── context/
│   └── AuthContext.jsx      # Decodes JWT claims (email, is_customer, is_vendor), persists session
├── routes/
│   ├── ProtectedRoute.jsx   # Role guards: CustomerOnly, VendorOnly
│   └── AppRouter.jsx
└── pages/
    ├── store/               # Home, Category/Search Catalog, ProductDetail (variant picker)
    ├── auth/                # Login, CustomerSignup, VendorSignup, VerifyOTP, ForgotPassword
    ├── customer/            # Profile, AddressBook, Cart, Checkout, OrderHistory
    └── vendor/              # VendorProductList, Create/Edit Product, ImageUpload, VariantsManager
```

### Key Frontend-to-Backend Rules
- **Role Routing from JWT Claims:** On login (`/api/login/`), decode the JWT `access` token payload (`is_customer`, `is_vendor`) to show either the **Customer Storefront/Cart** or **Vendor Dashboard** navigation.
- **Image URLs:** Product images come from `MEDIA_URL` (`/media/...`). Ensure React prepends the backend origin when `primary_image` is relative, or pass `request` in serializer context so Django returns full URLs.
- **Variant Selection:** Always send **`ProductVariant.id`** (not `Product.id`) when calling `POST /api/cart/items/`.
- **Email Verification Gate:** If `POST /api/orders/checkout/` returns `403` with `{"verification_required": true}` (from `IsEmailVerified`), redirect the user directly to the `/verify-otp` screen.
