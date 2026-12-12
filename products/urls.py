from django.urls import path
from . import views

urlpatterns = [
    path("api/categories/", views.CategoryListView.as_view(), name="category-list"),
    path(
        "api/subcategories/",
        views.SubCategoryListView.as_view(),
        name="subcategory-list",
    ),
    path(
        "api/variant-attributes/",
        views.VariantAttributeListView.as_view(),
        name="variant-attribute-list",
    ),
    path("api/products/", views.ProductListView.as_view(), name="products-list"),
    path(
        "api/products/<int:pk>/",
        views.ProductDetailView.as_view(),
        name="product-detail",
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
        "api/products/<int:product_id>/attribute-values/",
        views.ProductAttributeValueListCreateView.as_view(),
        name="product-attribute-value-list-create",
    ),
    path(
        "api/store/products/",
        views.PublicProductListView.as_view(),
        name="public-product-list",
    ),
    path(
        "api/store/products/<int:pk>/",
        views.PublicProductDetailView.as_view(),
        name="public-product-detail",
    ),
    path(
        "api/product-variants/<int:pk>/",
        views.ProductVariantDetailView.as_view(),
        name="vendor-product-variants",
    ),
    path(
        "api/product-attribute-values/<int:pk>/",
        views.ProductAttributeValueDetailView.as_view(),
        name="product-attribute-value",
    ),
]
