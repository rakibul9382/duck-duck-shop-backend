from django.db import models
from users.models import CustomUser
# Create your models here.

# Electronics
# Clothing
# Beauty
# Home & Kitchen


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

# Electronics
#  ├── Mobiles
#  ├── Laptops
#  ├── Tablets
#  ├── Headphones
#  ├── Cameras
#  └── Smart Watches


class SubCategory(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="subcategories"
    )
    name = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    allowed_attributes = models.ManyToManyField(
        "VariantAttribute",
        blank=True,
        related_name="subcategories",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_subcategory_per_category"
            )
        ]

    def __str__(self):
        return self.name


class Product(models.Model):
    vendor = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="products"
    )

    subcategory = models.ForeignKey(
        SubCategory,
        on_delete=models.PROTECT,
        related_name="products"
    )

    name = models.CharField(max_length=255)
    description = models.TextField()

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} : {self.id}"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"
    )

    image = models.ImageField(upload_to="products/")

    is_primary = models.BooleanField(default=False)
    position = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "position"],
                name="unique_image_position_per_product"
            )
        ]


class VariantAttribute(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ProductAttributeValue(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="attribute_values"
    )
    
    attribute = models.ForeignKey(
        VariantAttribute,
        on_delete=models.CASCADE,
        related_name="values"
    )

    value = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "attribute", "value"],
                name="unique_value_per_product_attribute"
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {self.attribute.name}: {self.value}"


class ProductVariant(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants"
    )

    sku = models.CharField(max_length=100, unique=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    stock = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    options = models.ManyToManyField(
        ProductAttributeValue,
        related_name="variants"
    )

    def __str__(self):
        return f"{self.product.name} - {self.sku}"


class ProductAttribute(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variant_attributes"
    )

    attribute = models.ForeignKey(
        VariantAttribute,
        on_delete=models.CASCADE,
        related_name="product_attributes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "attribute"],
                name="unique_product_attribute"
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {self.attribute.name}"