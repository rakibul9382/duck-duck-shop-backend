from django.shortcuts import render
from rest_framework.generics import (
    ListAPIView,
    RetrieveDestroyAPIView,
    CreateAPIView,
)
from .models import Cart
from .serializers import CartSerializer, CartItemSerializer, AddCartItemSerializer
from users.permissions import IsCustomer


class AddToCartView(CreateAPIView):
    serializer_class = AddCartItemSerializer
    permission_classes = [IsCustomer]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["cart"] = getattr(self.request.user, "cart", None)
        return context

    def perform_create(self, serializer):
        cart = serializer.context["cart"] or Cart.objects.create(user=self.request.user)
        serializer.save(cart=cart)
