from rest_framework import serializers
from .models import Order, OrderItems
from users.models import UserAddress
from django.db import transaction
from cart.models import CartItem
from django.db.models import F
from .utils import generate_order_number
from decimal import Decimal


class OrderCheckoutSerializer(serializers.ModelSerializer):
    order_status = serializers.ChoiceField(
        source="status", choices=Order.OrderStatus.choices, read_only=True
    )
    payment_status = serializers.ChoiceField(
        choices=Order.PaymentStatus.choices, read_only=True
    )
    shipping_address_id = serializers.PrimaryKeyRelatedField(
        queryset=UserAddress.objects.none(),
        source="address",
        write_only=True,
        allow_null=True,
        required=False,
    )

    class Meta:
        model = Order
        fields = [
            "order_status",
            "payment_status",
            "order_number",
            "shipping_address_id",
            "total_amount",
            "shipping_full_name",
            "shipping_phone",
            "shipping_address_line1",
            "shipping_address_line2",
            "shipping_city",
            "shipping_state",
            "shipping_postal_code",
            "shipping_country",
        ]

        read_only_fields = [
            "order_number",
            "total_amount",
        ]
        extra_kwargs = {
            "shipping_full_name": {"required": False},
            "shipping_phone": {"required": False},
            "shipping_address_line1": {"required": False},
            "shipping_address_line2": {"allow_blank": True},
            "shipping_city": {"required": False},
            "shipping_state": {"required": False},
            "shipping_postal_code": {"required": False},
            "shipping_country": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["shipping_address_id"].queryset = UserAddress.objects.filter(
                user=request.user
            )

    def validate(self, attrs):
        address = attrs.get("address")
        request = self.context.get("request")

        has_manual_address = any(
            [
                attrs.get("shipping_full_name"),
                attrs.get("shipping_phone"),
                attrs.get("shipping_address_line1"),
                attrs.get("shipping_city"),
                attrs.get("shipping_state"),
                attrs.get("shipping_postal_code"),
                attrs.get("shipping_country"),
            ]
        )

        if (
            not address
            and not has_manual_address
            and request
            and request.user.is_authenticated
        ):
            default_address = UserAddress.objects.filter(
                user=request.user, is_default=True
            ).first()
            if default_address:
                attrs["address"] = default_address
                address = default_address

        if not address:
            required_fields = [
                "shipping_full_name",
                "shipping_phone",
                "shipping_address_line1",
                "shipping_city",
                "shipping_state",
                "shipping_postal_code",
                "shipping_country",
            ]

            missing = [field for field in required_fields if not attrs.get(field)]
            if missing:
                raise serializers.ValidationError(
                    {
                        field: "This field is required when no saved address is selected."
                        for field in missing
                    }
                )
        return super().validate(attrs)

    def create(self, validated_data):
        user = self.context["request"].user
        address = validated_data.get("address")
        if address:
            validated_data["shipping_full_name"] = address.full_name
            validated_data["shipping_phone"] = str(address.phone_number)
            validated_data["shipping_address_line1"] = address.address_line1
            validated_data["shipping_address_line2"] = address.address_line2 or ""
            validated_data["shipping_city"] = address.city
            validated_data["shipping_state"] = address.state
            validated_data["shipping_postal_code"] = address.postal_code
            validated_data["shipping_country"] = address.country

        with transaction.atomic():
            cart_items = list(
                CartItem.objects.filter(cart__user=user)
                .select_related("variant__product__subcategory__category")
                .select_for_update(of=("self", "variant"))
                .order_by("variant_id")
            )

            if not cart_items:
                raise serializers.ValidationError({"message": "Your Cart is Empty."})

            total_amount = Decimal("0.00")
            order = Order.objects.create(
                user=user,
                total_amount=total_amount,
                order_number=generate_order_number(),
                **validated_data,
            )
            order_item = []
            for item in cart_items:
                variant = item.variant
                if not (
                    variant.is_active
                    and variant.product.is_active
                    and variant.product.subcategory.is_active
                    and variant.product.subcategory.category.is_active
                ):
                    raise serializers.ValidationError(
                        {"detail": f"{variant.product.name} is no longer available."}
                    )
                if variant.stock < item.quantity:
                    raise serializers.ValidationError(
                        {
                            "detail": f"Insufficient stock for {variant.product.name}. "
                            f"Available: {variant.stock}, Requested: {item.quantity}."
                        }
                    )
                variant.stock = F("stock") - item.quantity
                variant.save(update_fields=["stock"])

                line_total = item.quantity * variant.price
                total_amount += line_total
                order_item.append(
                    OrderItems(
                        order=order,
                        variants=variant,
                        quantity=item.quantity,
                        unit_price=variant.price,
                        line_total=line_total,
                        vendor=variant.product.vendor,
                        product_name=variant.product.name,
                        varient_sku=variant.sku,
                    )
                )
            OrderItems.objects.bulk_create(order_item)
            order.total_amount = total_amount
            order.save(update_fields=["total_amount"])
            CartItem.objects.filter(cart_id=cart_items[0].cart_id).delete()
            return order


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItems
        fields = [
            "variants",
            "quantity",
            "order",
            "varient_sku",
            "vendor",
            "product_name",
            "unit_price",
            "line_total",
        ]
        read_only_fields = fields


class OrderListSerializer(serializers.ModelSerializer):
    total_items = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "total_amount",
            "total_items",
            "created_at",
        ]
        read_only_fields = fields


class OrderDetailSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "total_amount",
            "shipping_full_name",
            "shipping_phone",
            "shipping_address_line1",
            "shipping_address_line2",
            "shipping_city",
            "shipping_state",
            "shipping_postal_code",
            "shipping_country",
            "created_at",
            "items",
        ]
        read_only_fields = fields
