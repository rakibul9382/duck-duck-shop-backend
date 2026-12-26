from django.urls import path
from . import views

urlpatterns = [
    path("api/cart/", views.CustomerCart.as_view(), name="customer-cart"),
    path("api/cart/items/", views.AddToCartView.as_view(), name="add-item"),
    path(
        "api/cart/items/<int:pk>/",
        views.ModifyCartItem.as_view(),
        name="cart-item-detail",
    ),
]
