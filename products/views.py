from rest_framework.response import Response
from .models import (
    Category,
    SubCategory,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttribute,
    ProductAttributeValue
)
from .serializers import (
    CategorySerializer,
    SubCategorySerializer,
    ProductSerializer,
    ProductImageSerializer,
    ProductVariantSerializer,
    ProductAttributeSerializer,
    ProductAttributeValueSerializer
)
from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from users.permissions import IsVendor
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404

# Create your views here.


class CategoryListView(ListAPIView):
    permission_classes = [IsVendor]
    serializer_class = CategorySerializer

    def get_queryset(self):
        queryset = Category.objects.filter(is_active=True)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset


class SubCategoryListView(ListAPIView):
    permission_classes = [IsVendor]
    serializer_class = SubCategorySerializer

    def get_queryset(self):
        queryset = SubCategory.objects.filter(is_active=True)

        category_id = self.request.query_params.get("category")
        search = self.request.query_params.get("search")

        if category_id:
            queryset = queryset.filter(
                category_id=category_id
            )

        if search:
            queryset = queryset.filter(
                name__icontains=search
            )

        return queryset


class ProductListView(ListCreateAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.filter(vendor=self.request.user, is_active=True)
        subcategory_name = self.request.query_params.get("subcategory_name")
        if subcategory_name:
            queryset = queryset.filter(subcategory__name__icontains=subcategory_name)
        return queryset

    def perform_create(self, serializer):
        serializer.save(vendor=self.request.user)


class ProductDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(
            vendor=self.request.user,
            is_active=True
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()


class ProductImageListCreateView(ListCreateAPIView):
    serializer_class = ProductImageSerializer
    permission_classes = [IsVendor]

    def get_queryset(self):
        product_id = self.kwargs["product_id"]
        user = self.request.user
        return ProductImage.objects.filter(
            product_id=product_id,
            product__vendor=user
        ).order_by("position")

    def perform_create(self, serializer):
        product_id = self.kwargs["product_id"]

        product = get_object_or_404(
            Product,
            id=product_id,
            vendor=self.request.user,
            is_active=True
        )

        last_image = ProductImage.objects.filter(
            product=product
        ).order_by("-position").first()

        next_position = (
            last_image.position + 1
            if last_image
            else 1
        )

        serializer.save(
            product=product,
            position=next_position
        )


class ProductImageDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ProductImageSerializer
    permission_classes = [IsVendor]

    def get_queryset(self):
        return ProductImage.objects.filter(
            product__vendor=self.request.user
        )


class ProductVariants(ListCreateAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductVariantSerializer

    def get_queryset(self):
        product_id = self.kwargs["product_id"]
        return ProductVariant.objects.filter(
            product_id=product_id,
            product__vendor=self.request.user,
            is_active=True,
        )

    def perform_create(self, serializer):
        product_id = self.kwargs["product_id"]
        product = get_object_or_404(
            Product,
            id=product_id,
            vendor=self.request.user,
        )
        serializer.save(product=product)


class ProductAttributeListCreateView(ListCreateAPIView):

    permission_classes = [IsVendor]
    serializer_class = ProductAttributeSerializer

    def get_queryset(self):
        return ProductAttribute.objects.filter(
            product_id=self.kwargs["product_id"],
            product__vendor=self.request.user,
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()

        product = get_object_or_404(
            Product,
            id=self.kwargs["product_id"],
            vendor=self.request.user,
        )

        context["product"] = product

        return context

    def perform_create(self, serializer):
        product = get_object_or_404(
            Product,
            id=self.kwargs["product_id"],
            vendor=self.request.user,
        )

        serializer.save(product=product)


class ProductAttributeValueListCreateView(ListCreateAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductAttributeValueSerializer

    def get_queryset(self):
        return ProductAttributeValue.objects.filter(
            product_id=self.kwargs["product_id"],
            product__vendor=self.request.user,
        ).select_related(
            "attribute"
        ).order_by(
            "attribute__name",
            "value"
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        product = get_object_or_404(
            Product,
            id=self.kwargs["product_id"],
            vendor=self.request.user,
        )
        context["product"] = product
        return context

    def perform_create(self, serializer):
        product = get_object_or_404(
            Product,
            id=self.kwargs["product_id"],
            vendor=self.request.user,
        )
        serializer.save(product=product)