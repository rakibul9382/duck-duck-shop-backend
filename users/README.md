# Users App (`users/`)

Authentication, registration (Customer & Vendor), OTP verification, JWT session management, user profiles, address management, password recovery, and role permissions for the ShopHub backend.

---

## Folder Structure

```text
users/
├── migrations/
│   ├── 0001_initial.py
│   └── 0002_useraddress.py
├── tests/
│   ├── conftest.py
│   ├── test_address.py
│   ├── test_auth.py
│   ├── test_customer_signup.py
│   ├── test_password.py
│   ├── test_profile.py
│   └── test_vendor_signup.py
├── admin.py
├── apps.py
├── models.py
├── permissions.py
├── serializers.py
├── tasks.py
├── tests.py
├── urls.py
├── utils.py
└── views.py
```

---

## Models (`users/models.py`)

| Model | Purpose | Key Fields |
|---|---|---|
| `CustomUser` | Primary auth user (`AbstractUser`, `USERNAME_FIELD = 'email'`) | `email`, `phone_number`, `avatar`, `is_customer`, `is_vendor`, `is_verify`, `role`, `full_name` |
| `CustomerProfile` | Customer-specific details (1-to-1 with `CustomUser`) | `user`, `dob`, `gender` (`M`, `F`, `O`, `X`), `created_at`, `updated_at` |
| `VendorProfile` | Seller onboarding & verification (1-to-1 with `CustomUser`) | `user`, `full_name`, `business_name`, `business_address`, `gst_number`, `address_proof`, `address`, `business_category`, `verification_status` (`PENDING`, `VERIFIED`, `REJECTED`) |
| `UserAddress` | Saved shipping/billing addresses (many-to-1 with `CustomUser`) | `user`, `full_name`, `phone_number`, `address_line1`, `address_line2`, `city`, `state`, `postal_code`, `country`, `is_default` |

---

## API Endpoints (`users/urls.py`)

### Authentication & Registration

| Method | Endpoint | View | Auth / Permission | Notes |
|---|---|---|---|---|
| `POST` | `/api/user/signup/` | `CustomerSignUp` | `AllowAny` | Creates `CustomUser` + `CustomerProfile`, caches 6-digit OTP (`otp_<email>`, TTL 5m), sends email via `send_email_task` |
| `POST` | `/api/vendor/signup/` | `VendorSignUp` | `AllowAny` | Creates `CustomUser` (`is_vendor=True`) + `VendorProfile` (`PENDING`), sends application email via `send_email_task` |
| `POST` | `/api/login/` | `CustomTokenObtainPairView` | `AllowAny` | Returns JWT `access` & `refresh` tokens with `email`, `is_customer`, `is_vendor` claims |
| `POST` | `/api/token/refresh/` | `TokenRefreshView` | `AllowAny` | Refreshes JWT access token |
| `POST` | `/api/logout/` | `TokenBlacklistView` | `AllowAny` | Blacklists refresh token (expired tokens cleaned by `flush_expired_tokens_task`) |
| `POST` | `/api/verify-otp/` | `VerifyUserView` | `AllowAny` | Validates cached OTP and sets `user.is_verify = True` |
| `POST` | `/api/resend-otp/` | `ResendOTPView` | `AllowAny` | Generates a new 5-minute OTP and emails it |

### Profile & Addresses

| Method | Endpoint | View | Auth / Permission | Notes |
|---|---|---|---|---|
| `GET`, `PUT`, `PATCH` | `/api/profile/` | `UserProfileView` | `IsAuthenticated` | Reads/updates `CustomUser` + `CustomerProfile` (`first_name`, `last_name`, `phone_number`, `gender`, `dob`) |
| `GET`, `POST` | `/api/addresses/` | `UserAddressListCreateView` | `IsAuthenticated` | Lists user's addresses or creates a new one; unset previous defaults when `is_default=True` |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/addresses/<int:pk>/` | `UserAddressDetailView` | `IsAuthenticated` | Scoped to `request.user` |

### Password Management

| Method | Endpoint | View | Auth / Permission | Notes |
|---|---|---|---|---|
| `PUT` | `/api/change-password/` | `UserPasswordChange` | `IsAuthenticated` | Checks `old_password`, validates `new_password` != `old_password` and matches `confirm_password` |
| `POST` | `/api/forgot-password/` | `ForgetPasswordView` | `AllowAny` | Sends 5-minute OTP to email if user exists; always returns generic 200 response |
| `POST` | `/api/reset-password/` | `ResetPasswordView` | `AllowAny` | Verifies email + cached OTP and sets new password |

---

## Permissions (`users/permissions.py`)

- `IsEmailVerified`: Allows access only when `request.user.is_verify` is `True`; otherwise raises `403` with `verification_required: True`.
- `IsVendor`: Allows access for authenticated users where `is_vendor` or `is_superuser` is `True`.
- `IsVerifiedVendor`: Allows access only for authenticated vendors whose `vendor_profile.verification_status == 'VERIFIED'`.

---

## Background Tasks & Cache (`users/tasks.py`, `users/utils.py`)

- **OTP Cache:** `generate_otp(email)` stores a 6-digit string in Redis under `otp_<email>` with a 300-second timeout.
- **Email Sending:** `send_email_task` executes `django.core.mail.send_mail` asynchronously via Celery.

---

## Running Tests

```bash
docker compose exec web pytest users/tests -v
```

Current test coverage (`40 passed`):
- `test_address.py` (6 tests)
- `test_auth.py` (7 tests)
- `test_customer_signup.py` (7 tests)
- `test_password.py` (7 tests)
- `test_profile.py` (3 tests)
- `test_vendor_signup.py` (10 tests)

---

## Remaining Tasks & Known Issues to Fix

### Missing Features
- [ ] **Vendor Profile API**: Add endpoint(s) for vendors to view/update `VendorProfile` (`business_name`, `gst_number`, `business_category`, `business_address`, `address_proof`, and read-only `verification_status`).
- [ ] **Admin Vendor Verification API**: Add admin endpoints to list pending vendors and approve/reject `VendorProfile.verification_status` (`VERIFIED` / `REJECTED`) with notification email.
- [ ] **Avatar Support**: Expose `avatar` in `UserProfileSerializer` (`users/serializers.py`) for upload/display on `/api/profile/`.
- [ ] **Vendor Signup OTP**: Generate and send verification OTP in `VendorSignUp` (`users/views.py`) or explicitly document whether vendors verify separately via `/api/resend-otp/`.

### Bugs & Config Fixes
- [ ] **Fix Django Email Settings (`config/settings.py`)**: Replace non-standard `MAILERS = {...}` with `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `EMAIL_USE_TLS` so Celery's `send_mail()` works outside mocked tests.
- [ ] **Remove Hardcoded `from_email` (`users/views.py`)**: Replace hardcoded `"skrakibulislam9623@gmail.com"` in `CustomerSignUp`, `VendorSignUp`, `ResendOTPView`, and `ForgetPasswordView` with `settings.DEFAULT_FROM_EMAIL`.
- [ ] **Clean Email Copy (`users/views.py`)**: Fix `"Vendor Application Received - shopHub]"`, `"[Store Name]"`, and `"[App/Company Name]"`.
- [ ] **Guard `IsVerifiedVendor` (`users/permissions.py`)**: Check `hasattr(request.user, "vendor_profile")` before reading `request.user.vendor_profile.verification_status` to prevent `RelatedObjectDoesNotExist` (`500` error).
- [ ] **Validate `gender` Choices (`users/serializers.py`)**: Change `UserProfileSerializer.gender` from `serializers.CharField` to `serializers.ChoiceField(choices=CustomerProfile.Gender.choices, ...)` so invalid values are rejected.
- [ ] **Align `change-password` HTTP Method (`users/views.py` / root `README.md`)**: `UserPasswordChange` currently only accepts `PUT`, while root `README.md` documents `POST` (consider supporting `POST` or updating docs).
- [ ] **Harden OTP Endpoints (`users/views.py`)**: Avoid user-enumeration `404` responses in `VerifyUserView`/`ResendOTPView` if desired, skip/reject resend when `user.is_verify` is already `True`, and add resend cooldown/rate limiting.

### Code Cleanup
- [ ] Remove unused `generate_token` helper (`users/utils.py`) and its unused call in `ForgetPasswordView` (`users/views.py`).
- [ ] Remove unused duplicate `send_otp_email_task` (`users/tasks.py`).
- [ ] Remove unused imports (`IsAdminUser`, `default_token_generator` in `users/views.py`) and the empty `users/tests.py` file.
