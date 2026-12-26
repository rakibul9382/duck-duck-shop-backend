from django.db.models import Prefetch
from rest_framework import status
from rest_framework.generics import (
    CreateAPIView,
    RetrieveDestroyAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.response import Response
from users.permissions import IsCustomer
from .models import Cart, CartItem
from .serializers import (
    AddCartItemSerializer,
    CartItemSerializer,
    CartSerializer,
    UpdateCartItemSerializer,
)


class AddToCartView(CreateAPIView):
    """Add a product variant to the authenticated customer's cart."""

    serializer_class = AddCartItemSerializer
    permission_classes = [IsCustomer]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["cart"] = getattr(self.request.user, "cart", None)
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = serializer.context["cart"] or Cart.objects.create(user=request.user)
        item = serializer.save(cart=cart)
        read_serializer = CartItemSerializer(
            item, context=self.get_serializer_context()
        )
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)


class CustomerCart(RetrieveDestroyAPIView):
    """Retrieve the customer's cart or clear all items from it."""

    serializer_class = CartSerializer
    permission_classes = [IsCustomer]

    def get_object(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        if self.request.method == "GET":
            cart = Cart.objects.prefetch_related(
                Prefetch(
                    "items",
                    queryset=CartItem.objects.select_related(
                        "variant", "variant__product"
                    ).prefetch_related("variant__options__attribute"),
                )
            ).get(pk=cart.pk)
        self.check_object_permissions(self.request, cart)
        return cart

    def perform_destroy(self, instance):
        instance.items.all().delete()


class ModifyCartItem(RetrieveUpdateDestroyAPIView):
    """Retrieve, update quantity (0 removes item), or delete a cart item."""

    permission_classes = [IsCustomer]

    def get_queryset(self):
        return (
            CartItem.objects.filter(cart__user=self.request.user)
            .select_related("variant", "variant__product")
            .prefetch_related("variant__options__attribute")
        )

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return UpdateCartItemSerializer
        return CartItemSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        if serializer.validated_data.get("quantity") == 0:
            self.perform_destroy(instance)
            return Response(status=status.HTTP_204_NO_CONTENT)

        self.perform_update(serializer)
        read_serializer = CartItemSerializer(
            serializer.instance, context=self.get_serializer_context()
        )
        return Response(read_serializer.data, status=status.HTTP_200_OK)
