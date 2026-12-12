from rest_framework import serializers
from .models import (
    Category,
    SubCategory,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttributeValue,
    VariantAttribute,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "description",
        ]


class VariantAttributeSerializer(serializers.ModelSerializer):
    """Read-only serializer exposing active variant attribute IDs and names."""

    class Meta:
        model = VariantAttribute
        fields = [
            "id",
            "name",
        ]


class SubCategorySerializer(serializers.ModelSerializer):
    allowed_attributes = serializers.SerializerMethodField()

    class Meta:
        model = SubCategory
        fields = [
            "id",
            "category",
            "name",
            "allowed_attributes",
            "created_at",
        ]

    def get_allowed_attributes(self, obj):
        active_attributes = [
            attr for attr in obj.allowed_attributes.all() if attr.is_active
        ]
        return VariantAttributeSerializer(active_attributes, many=True).data


class ProductSerializer(serializers.ModelSerializer):

    vendor_name = serializers.CharField(source="vendor.get_full_name", read_only=True)
    subcategory_name = serializers.CharField(source="subcategory.name", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "vendor",
            "vendor_name",
            "subcategory",
            "subcategory_name",
            "name",
            "description",
            "price",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "vendor"]


class PublicProductListSerializer(serializers.ModelSerializer):
    """Read-only product serializer for public storefront listings."""

    subcategory_name = serializers.CharField(source="subcategory.name", read_only=True)
    category = serializers.IntegerField(
        source="subcategory.category_id", read_only=True
    )
    category_name = serializers.CharField(
        source="subcategory.category.name", read_only=True
    )
    store_name = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "price",
            "category",
            "category_name",
            "subcategory",
            "subcategory_name",
            "store_name",
            "primary_image",
            "created_at",
        ]
        read_only_fields = fields

    def get_store_name(self, obj):
        vendor_profile = getattr(obj.vendor, "vendor_profile", None)
        if vendor_profile and vendor_profile.business_name:
            return vendor_profile.business_name
        return obj.vendor.full_name or None

    def get_primary_image(self, obj):
        # Iterate prefetched images in memory to avoid extra per-product queries.
        images = list(obj.images.all())
        if not images:
            return None
        image_obj = next((img for img in images if img.is_primary), images[0])
        if not image_obj.image:
            return None
        request = self.context.get("request")
        url = image_obj.image.url
        return request.build_absolute_uri(url) if request else url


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

    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "product_name",
            "product",
            "sku",
            "price",
            "stock",
            "is_active",
            "options",
        ]
        read_only_fields = ["id", "product_name", "product"]
        extra_kwargs = {"is_active": {"write_only": True}}

    def validate_options(self, options):
        product = self.context.get("product") or getattr(self.instance, "product", None)
        if product and any(opt.product_id != product.id for opt in options):
            raise serializers.ValidationError(
                "All options must belong to this product."
            )
        return options


class ProductAttributeValueSerializer(serializers.ModelSerializer):

    attribute_name = serializers.CharField(source="attribute.name", read_only=True)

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
        product = self.context.get("product") or getattr(self.instance, "product", None)
        if product:
            if not product.subcategory.allowed_attributes.filter(
                id=attribute.id
            ).exists():
                raise serializers.ValidationError(
                    "This attribute is not allowed for this product's subcategory."
                )

        return attribute

    def validate(self, attrs):
        product = self.context.get("product") or getattr(self.instance, "product", None)
        attribute = attrs.get("attribute", getattr(self.instance, "attribute", None))
        raw_value = attrs.get("value", getattr(self.instance, "value", ""))

        clean_value = raw_value.strip()

        queryset = ProductAttributeValue.objects.filter(
            product=product, attribute=attribute, value__iexact=clean_value
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                "This attribute value already exists for this product."
            )

        if "value" in attrs:
            attrs["value"] = clean_value
        return attrs


class PublicProductVarientOptionSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source="attribute.name", read_only=True)

    class Meta:
        model = ProductAttributeValue
        fields = ["id", "attribute_name", "value"]


class PublicProductVarientSerializer(serializers.ModelSerializer):
    options = PublicProductVarientOptionSerializer(many=True, read_only=True)

    class Meta:
        model = ProductVariant
        fields = ["id", "sku", "price", "stock", "options"]


class ProductDetailSerializer(PublicProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = serializers.SerializerMethodField()

    class Meta(PublicProductListSerializer.Meta):
        fields = PublicProductListSerializer.Meta.fields + [
            "description",
            "images",
            "variants",
        ]
        read_only_fields = fields

    def get_variants(self, obj):
        active_variants = [v for v in obj.variants.all() if v.is_active]
        return PublicProductVarientSerializer(active_variants, many=True).data
