from django.urls import path
from . import views

urlpatterns = [
    path(
        "api/orders/checkout/", views.OrderCheckoutView.as_view(), name="order-checkout"
    ),
    path("api/orders/", views.OrderListView.as_view(), name="order-list"),
    path(
        "api/orders/<str:order_number>/",
        views.OrderDetailView.as_view(),
        name="order-detail",
    ),
    path(
        "api/orders/<str:order_number>/cancel/",
        views.OrderCancelView.as_view(),
        name="order-cancel",
    ),
]
