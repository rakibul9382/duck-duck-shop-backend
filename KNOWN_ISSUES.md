# Known Issues & Fixes Backlog

Issues identified on branch `featrure-products` (commit `323b634`) to fix later.

---

## `users/`

- [ ] **Broken Profile Tests (`users/tests/test_profile.py`)**
  - Lines `5`, `18`, and `32` still call `"/api/profile/"`, which returns `404` since `users/urls.py` moved the route to `"api/customer-profile/"`.
  - **Fix:** Update all 3 requests to `"/api/customer-profile/"` and add a test verifying vendors (`is_vendor=True`) receive `403`.

- [ ] **Validate `gender` Choices & Length (`users/serializers.py`)**
  - `CustomerProfileSerializer.gender` (lines `150–152`) uses `serializers.CharField(...)` without `choices` or `max_length=20`, while `CustomerProfile.gender` (`users/models.py` lines `53–57`) uses `choices=Gender.choices` and `max_length=20`.
  - Invalid values pass validation, and values longer than 20 chars raise a database `DataError` (`500`).
  - **Fix:** Change to `serializers.ChoiceField(choices=CustomerProfile.Gender.choices, source="customer_profile.gender", allow_blank=True, required=False)`.
  - Also clean up redundant `"created_at": {"read_only": True}` in `extra_kwargs` (line `176`) and the duplicate `from .models import CustomerProfile` inside `update()` (line `193`).

- [ ] **Guard `IsVerifiedVendor` Against Missing Profile (`users/permissions.py`)**
  - `IsVerifiedVendor.has_permission` (lines `42–56`) accesses `request.user.vendor_profile.verification_status` without checking `hasattr(request.user, "vendor_profile")`, which raises `RelatedObjectDoesNotExist` (`500`) if a user has `is_vendor=True` without a `VendorProfile`.
  - **Fix:** Add `if not hasattr(request.user, "vendor_profile"): return False` before reading `verification_status`.

- [ ] **Update `users` Documentation (`users/README.md` & `README.md`)**
  - `users/README.md` (lines `65`, `115`, `123`) and `README.md` (line `242`) still reference `/api/profile/`, `UserProfileView`, and `UserProfileSerializer`.

---

## `products/`

- [ ] **`ProductVariantSerializer` `write_only_fields` & `options` Validation (`products/serializers.py`)**
  - Line `90` sets `write_only_fields = ['is_active']` in `Meta`, which is not a standard DRF `ModelSerializer.Meta` attribute and is ignored.
  - **Fix:** Move it to `extra_kwargs = {"is_active": {"write_only": True}}` (or declare the field explicitly).
  - `options` (`ManyToManyField` to `ProductAttributeValue`) is not validated to belong to the variant's `product`, allowing attribute values from a different product to be linked.
  - **Fix:** Validate `options` against `product` in `ProductVariantSerializer`.

- [ ] **Duplicate Constraint `500` Errors on Attributes & Attribute Values (`products/serializers.py`)**
  - `ProductAttribute` (`unique_product_attribute` on `(product, attribute)`) and `ProductAttributeValue` (`unique_value_per_product_attribute` on `(product, attribute, value)`) enforce DB uniqueness, while `product` is `read_only` and passed in `perform_create`.
  - Submitting a duplicate attribute or value passes DRF validation and raises `IntegrityError` (`500`).
  - **Fix:** Check for existing `(product, attribute)` / `(product, attribute, value)` in `validate()` and raise `serializers.ValidationError` (`400`).

- [ ] **Missing `product` Context in `ProductAttributeValueListCreateView`? (Verify `products/views.py`)**
  - `ProductAttributeValueListCreateView.get_serializer_context()` passes `context["product"]`, which works for `ProductAttributeValueSerializer.validate_attribute()`, while `ProductVariantSerializer` does not receive `product` in `context` in `ProductVariants`.
  - **Fix:** Pass `product` in `ProductVariants.get_serializer_context()` if validating `options` against the product.

---

## Git & Test Environment Notes

- [ ] **Branch Naming Typo:** Current branch is named `featrure-products` (typo in `featrure`); rename or open a PR to `main` when ready.
- [ ] **Running Tests:** Run tests inside Docker (`docker compose exec web pytest users/tests -v`) since PostgreSQL host `db` resolves on the Docker Compose network.
