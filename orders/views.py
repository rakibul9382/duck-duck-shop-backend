from rest_framework.generics import CreateAPIView, ListAPIView, RetrieveAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404
from users.permissions import IsCustomer, IsEmailVerified
from products.models import ProductVariant
from .models import Order, OrderItems
from .serializers import (
    OrderCheckoutSerializer,
    OrderListSerializer,
    OrderDetailSerializer,
)
from django.db.models.functions import Coalesce


class OrderCheckoutView(CreateAPIView):
    serializer_class = OrderCheckoutSerializer
    permission_classes = [IsCustomer, IsEmailVerified]


class OrderListView(ListAPIView):
    serializer_class = OrderListSerializer
    permission_classes = [IsCustomer, IsEmailVerified]

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .annotate(total_items=Coalesce(Sum("items__quantity"), 0))
            .order_by("-created_at")
        )


class OrderDetailView(RetrieveAPIView):
    serializer_class = OrderDetailSerializer
    permission_classes = [IsCustomer]
    lookup_field = "order_number"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


class OrderCancelView(APIView):
    """Cancel a pending/confirmed order and atomically restore variant stock."""

    permission_classes = [IsCustomer]

    def post(self, request, order_number):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                order_number=order_number,
                user=request.user,
            )

            if order.status == Order.OrderStatus.CANCELLED:
                return Response(
                    {"detail": "Order is already cancelled."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if order.status in (
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ):
                return Response(
                    {
                        "detail": "Cannot cancel an order that has already been shipped or delivered."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order_items = list(
                order.items.filter(variants__isnull=False).order_by("variants_id")
            )
            variant_ids = [item.variants_id for item in order_items]
            if variant_ids:
                locked_variants = {
                    variant.id: variant
                    for variant in ProductVariant.objects.select_for_update().filter(
                        id__in=variant_ids
                    )
                }
                for item in order_items:
                    variant = locked_variants.get(item.variants_id)
                    if variant:
                        variant.stock = F("stock") + item.quantity
                        variant.save(update_fields=["stock"])

            order.status = Order.OrderStatus.CANCELLED
            update_fields = ["status", "updated_at"]
            if order.payment_status == Order.PaymentStatus.PAID:
                order.payment_status = Order.PaymentStatus.REFUNDED
                update_fields.append("payment_status")
            order.save(update_fields=update_fields)

        return Response(
            {
                "message": "Order cancelled successfully.",
                "order": OrderDetailSerializer(order).data,
            },
            status=status.HTTP_200_OK,
        )
