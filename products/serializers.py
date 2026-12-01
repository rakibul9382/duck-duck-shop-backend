from rest_framework import serializers
from .models import (
    Category,
    SubCategory,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttribute,
    ProductAttributeValue,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            'id',
            'name',
            "description",
        ]


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory
        fields = [
            'category',
            'name',
            'created_at',
        ]


class ProductSerializer(serializers.ModelSerializer):

    vendor_name = serializers.CharField(source='vendor.get_full_name', read_only=True)
    subcategory_name = serializers.CharField(source='subcategory.name', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'vendor',
            'vendor_name',
            'subcategory',
            'subcategory_name',
            'name',
            'description',
            'price',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'vendor']


class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage
        fields = [
            "id",
            "image",
            "is_primary",
            "position",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "position",
            "created_at",
        ]


class ProductVariantSerializer(serializers.ModelSerializer):

    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = ProductVariant
        fields = [
            'product_name',
            'product',
            'sku',
            'price',
            'stock',
            'is_active',
            'options'
        ]
        read_only_fields = ['product_name', 'product']
        write_only_fields = ['is_active']


class ProductAttributeSerializer(serializers.ModelSerializer):

    attribute_name = serializers.CharField(
        source="attribute.name",
        read_only=True
    )

    class Meta:
        model = ProductAttribute

        fields = [
            "id",
            "product",
            "attribute",
            "attribute_name",
        ]

        read_only_fields = [
            "id",
            "product",
        ]

    def validate_attribute(self, attribute):
        product = self.context["product"]

        if not product.subcategory.allowed_attributes.filter(
            id=attribute.id
        ).exists():
            raise serializers.ValidationError(
                "This attribute is not allowed for this product's subcategory."
            )

        return attribute

class ProductAttributeValueSerializer(serializers.ModelSerializer):

    attribute_name = serializers.CharField(
        source="attribute.name",
        read_only=True
    )

    class Meta:
        model = ProductAttributeValue
        fields = [
            "id",
            "product",
            "attribute",
            "attribute_name",
            "value",
        ]
        read_only_fields = ["id", "attribute_name", "product"]

    def validate_attribute(self, attribute):
        product = self.context.get("product")
        if product:
            if not product.subcategory.allowed_attributes.filter(id=attribute.id).exists():
                raise serializers.ValidationError(
                    "This attribute is not allowed for this product's subcategory."
                )
        return attribute