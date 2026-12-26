from rest_framework import serializers
from .models import Cart, CartItem
from products.serializers import PublicProductVarientSerializer
from decimal import Decimal
from products.models import ProductVariant


class CartItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="variant.product_id", read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    variant = PublicProductVarientSerializer(read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ["id", "product_id", "product_name", "variant", "quantity", "line_total"]

    def get_line_total(self, obj):
        return obj.quantity * obj.variant.price


class CartSerializer(serializers.ModelSerializer):

    items = CartItemSerializer(many=True, read_only=True)
    sub_total = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["items", "sub_total", "total_items"]

    def get_sub_total(self, obj):
        return sum(
            (item.variant.price * item.quantity for item in obj.items.all()),
            Decimal("0.00"),
        )

    def get_total_items(self, obj):
        return sum(item.quantity for item in obj.items.all())


class AddCartItemSerializer(serializers.ModelSerializer):
    variant_id = serializers.PrimaryKeyRelatedField(
        source="variant",
        queryset=ProductVariant.objects.filter(
            is_active=True,
            product__is_active=True,
            product__subcategory__is_active=True,
            product__subcategory__category__is_active=True,
        ),
        write_only=True,
    )

    quantity = serializers.IntegerField(min_value=1, default=1)

    class Meta:
        model = CartItem
        fields = ["id", "variant_id", "quantity"]

    def validate(self, attrs):
        cart = self.context.get("cart")
        variant = attrs["variant"]
        quantity = attrs["quantity"]
        existing = (
            CartItem.objects.filter(cart=cart, variant=variant).first()
            if cart
            else None
        )
        total_qty = (existing.quantity if existing else 0) + quantity

        if total_qty > variant.stock:
            raise serializers.ValidationError(
                {"quantity": f"Only {variant.stock} item(s) available in stock."}
            )

        self._existing_item = existing
        return attrs

    def create(self, validated_data):
        cart = validated_data.pop("cart")
        if self._existing_item:
            self._existing_item.quantity += validated_data["quantity"]
            self._existing_item.save(update_fields=["quantity"])
            return self._existing_item
        return CartItem.objects.create(cart=cart, **validated_data)


class UpdateCartItemSerializer(serializers.ModelSerializer):
    quantity = serializers.IntegerField(min_value=0)

    class Meta:
        model = CartItem
        fields = ["id", "quantity"]
        read_only_fields = ["id"]

    def validate_quantity(self, value):
        if value == 0:
            return value
        variant = self.instance.variant
        product = variant.product
        if (
            not variant.is_active
            or not product.is_active
            or not product.subcategory.is_active
            or not product.subcategory.category.is_active
        ):
            raise serializers.ValidationError("This product is no longer available.")
        if value > variant.stock:
            raise serializers.ValidationError(
                f"Only {variant.stock} item(s) available in stock."
            )
        return value
