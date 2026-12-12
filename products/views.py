from rest_framework.response import Response
from django.db.models import Q, Prefetch
from .models import (
    Category,
    SubCategory,
    Product,
    ProductImage,
    ProductVariant,
    ProductAttributeValue,
    VariantAttribute,
)
from .serializers import (
    CategorySerializer,
    SubCategorySerializer,
    VariantAttributeSerializer,
    ProductSerializer,
    PublicProductListSerializer,
    ProductImageSerializer,
    ProductVariantSerializer,
    ProductAttributeValueSerializer,
    ProductDetailSerializer,
)
from rest_framework.generics import (
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    RetrieveAPIView,
)
from users.permissions import IsVendor
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from django.shortcuts import get_object_or_404

# Create your views here.


class CategoryListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer

    def get_queryset(self):
        queryset = Category.objects.filter(is_active=True)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset


class SubCategoryListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = SubCategorySerializer

    def get_queryset(self):
        queryset = SubCategory.objects.filter(
            is_active=True, category__is_active=True
        ).prefetch_related(
            Prefetch(
                "allowed_attributes",
                queryset=VariantAttribute.objects.filter(is_active=True).order_by(
                    "name"
                ),
            )
        )

        category_id = self.request.query_params.get("category")
        search = self.request.query_params.get("search")

        if category_id:
            queryset = queryset.filter(category_id=category_id)

        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


class VariantAttributeListView(ListAPIView):
    """List active variant attributes, optionally filtered by subcategory or name."""

    permission_classes = [AllowAny]
    serializer_class = VariantAttributeSerializer

    def get_queryset(self):
        queryset = VariantAttribute.objects.filter(is_active=True).order_by("name")
        subcategory_id = self.request.query_params.get("subcategory")
        search = self.request.query_params.get("search")

        if subcategory_id:
            if not subcategory_id.isdigit():
                return queryset.none()
            queryset = queryset.filter(
                subcategories__id=subcategory_id,
                subcategories__is_active=True,
            )

        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset.distinct()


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
        return Product.objects.filter(vendor=self.request.user, is_active=True)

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
            product_id=product_id, product__vendor=user
        ).order_by("position")

    def perform_create(self, serializer):
        product_id = self.kwargs["product_id"]

        product = get_object_or_404(
            Product, id=product_id, vendor=self.request.user, is_active=True
        )

        last_image = (
            ProductImage.objects.filter(product=product).order_by("-position").first()
        )

        next_position = last_image.position + 1 if last_image else 1

        serializer.save(product=product, position=next_position)


class ProductImageDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ProductImageSerializer
    permission_classes = [IsVendor]

    def get_queryset(self):
        return ProductImage.objects.filter(product__vendor=self.request.user)


class ProductVariants(ListCreateAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductVariantSerializer

    def _get_product(self):
        return get_object_or_404(
            Product,
            id=self.kwargs["product_id"],
            vendor=self.request.user,
        )

    def get_queryset(self):
        product_id = self.kwargs["product_id"]
        return ProductVariant.objects.filter(
            product_id=product_id,
            product__vendor=self.request.user,
            is_active=True,
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.request.method == "POST":
            context["product"] = self._get_product()
        return context

    def perform_create(self, serializer):
        serializer.save(product=self._get_product())


class ProductAttributeValueListCreateView(ListCreateAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductAttributeValueSerializer

    def get_queryset(self):
        return (
            ProductAttributeValue.objects.filter(
                product_id=self.kwargs["product_id"],
                product__vendor=self.request.user,
            )
            .select_related("attribute")
            .order_by("attribute__name", "value")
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
        serializer.save(product=serializer.context["product"])


class PublicProductListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicProductListSerializer

    def get_queryset(self):
        queryset = (
            Product.objects.filter(
                is_active=True,
                subcategory__is_active=True,
                subcategory__category__is_active=True,
            )
            .select_related(
                "subcategory",
                "subcategory__category",
                "vendor__vendor_profile",
            )
            .prefetch_related("images")
        )
        category = self.request.query_params.get("category")
        subcategory = self.request.query_params.get("subcategory")
        search = self.request.query_params.get("search")
        if category:
            if category.isdigit():
                queryset = queryset.filter(subcategory__category_id=category)
            else:
                queryset = queryset.filter(subcategory__category__name__iexact=category)

        if subcategory:
            if subcategory.isdigit():
                queryset = queryset.filter(subcategory_id=subcategory)
            else:
                queryset = queryset.filter(subcategory__name__iexact=subcategory)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        return queryset


class PublicProductDetailView(RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProductDetailSerializer

    def get_queryset(self):
        query = (
            Product.objects.filter(
                is_active=True,
                subcategory__is_active=True,
                subcategory__category__is_active=True,
            )
            .select_related(
                "subcategory", "subcategory__category", "vendor__vendor_profile"
            )
            .prefetch_related(
                "images",
                Prefetch(
                    "variants",
                    queryset=ProductVariant.objects.filter(
                        is_active=True
                    ).prefetch_related("options__attribute"),
                ),
            )
        )
        return query


class ProductVariantDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductVariantSerializer

    def get_queryset(self):
        return ProductVariant.objects.filter(
            product__vendor=self.request.user, is_active=True
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class ProductAttributeValueDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsVendor]
    serializer_class = ProductAttributeValueSerializer

    def get_queryset(self):
        return ProductAttributeValue.objects.filter(
            product__vendor=self.request.user,
        )
