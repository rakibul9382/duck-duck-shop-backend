from django.db import models
from users.models import UserAddress

# Create your models here.


class Order(models.Model):
    class OrderStatus(models.TextChoices):
        PENDING = "P", "Pending"
        CONFIRMED = "CNF", "Confirmed"
        SHIPPED = "SH", "Shipped"
        DELIVERED = "DEL", "Delivered"
        CANCELLED = "C", "Cancelled"

    class PaymentStatus(models.TextChoices):
        PAID = "P", "Paid"
        UNPAID = "UP", "Unpaid"
        FAILED = "FA", "Failed"
        REFUNDED = "REF", "Refunded"

    order_number = models.CharField(max_length=25, unique=True, null=False, blank=False)
    user = models.ForeignKey(
        "users.CustomUser", on_delete=models.PROTECT, related_name="orders"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(
        max_length=3, choices=OrderStatus.choices, default=OrderStatus.PENDING
    )
    payment_status = models.CharField(
        max_length=3, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID
    )

    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    address = models.ForeignKey(
        "users.UserAddress",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    # snapshot of user address
    shipping_full_name = models.CharField(max_length=150)
    shipping_phone = models.CharField(max_length=20)
    shipping_address_line1 = models.CharField(max_length=255)
    shipping_address_line2 = models.CharField(max_length=255, blank=True, default="")
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=20)
    shipping_country = models.CharField(max_length=100, default="India")


class OrderItems(models.Model):
    variants = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.SET_NULL,
        related_name="order_item",
        null=True,
        blank=True,
    )
    quantity = models.PositiveIntegerField()
    order = models.ForeignKey("Order", on_delete=models.CASCADE, related_name="items")
    vendor = models.ForeignKey(
        "users.CustomUser", on_delete=models.PROTECT, related_name="vendor_order_items"
    )

    # snapshot of product
    product_name = models.CharField(max_length=255, blank=False, null=False)
    varient_sku = models.CharField(max_length=50, blank=False, null=False)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)
