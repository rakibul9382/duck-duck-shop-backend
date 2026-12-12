from django.urls import path
from . import views

urlpatterns = [
    path("api/cart/items/", views.AddToCartView.as_view(), name="add-item"),
]
