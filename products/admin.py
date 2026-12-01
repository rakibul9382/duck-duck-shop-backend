from django.contrib import admin
from .models import (
    Category,
    SubCategory,
    ProductVariant,
    ProductImage,
    Product,
    VariantAttribute,
    ProductAttributeValue,
    ProductAttribute
)
# Register your models here.
admin.site.register(Category)
admin.site.register(SubCategory)
admin.site.register(Product)
admin.site.register(ProductImage)
admin.site.register(ProductVariant)
admin.site.register(VariantAttribute)
admin.site.register(ProductAttributeValue)
admin.site.register(ProductAttribute)