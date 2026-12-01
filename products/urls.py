from django.urls import path
from . import views

urlpatterns = [
    path(
        "api/categories/",
        views.CategoryListView.as_view(),
        name="category-list"
    ),
    path(
        "api/subcategories/",
        views.SubCategoryListView.as_view(),
        name="subcategory-list"
    ),
    path(
        "api/products/",
        views.ProductListView.as_view(),
        name="products-list"
    ),
    path(
        "api/products/<int:pk>/",
        views.ProductDetailView.as_view(),
        name="product-detail"
    ),
    path(
        "api/products/<int:product_id>/images/",
        views.ProductImageListCreateView.as_view(),
        name="product-image-list-create",
    ),

    path(
        "api/product-images/<int:pk>/",
        views.ProductImageDetailView.as_view(),
        name="product-image-detail",
    ),
    path(
        "api/products/<int:product_id>/variants/",
        views.ProductVariants.as_view(),
        name="product-variant-list-create",
    ),
    path(
        "api/products/<int:product_id>/attributes/",
        views.ProductAttributeListCreateView.as_view(),
        name="product-attribute-list-create",
    ),
    path(
        "api/products/<int:product_id>/attribute-values/",
        views.ProductAttributeValueListCreateView.as_view(),
        name="product-attribute-value-list-create"
    )
]
