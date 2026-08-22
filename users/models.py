from django.db import models
from django.contrib.auth.models import AbstractUser
from phonenumber_field.modelfields import PhoneNumberField
# Create your models here.


class CustomUser(AbstractUser):

    email = models.EmailField(
        unique=True,
        help_text="Required for order tracking and login."
    )
    phone_number = PhoneNumberField(blank=True, null=True, unique=True)
    avatar = models.ImageField(blank=True, null=True, upload_to='avatars/')
    is_customer = models.BooleanField(default=True)
    is_vendor = models.BooleanField(default=False)
    is_verify = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def role(self):
        return "Vendor" if self.is_vendor else "Customer"

    def __str__(self):
        return self.email


class CustomerProfile(models.Model):
    # |---user
    # ├── date_of_birth
    # ├── gender
    # ├── created_at
    # └── updated_at
    class Gender(models.TextChoices):
        MALE = "M", 'Male'
        FEMALE = "F", 'Female'
        OTHER = "O", "Other"
        PREFER_NOT_TO_SAY = "X", "Prefer not to say"
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='customer_profile'
    )
    dob = models.DateField(
        null=True,
        blank=True,
    )
    gender = models.CharField(
        max_length=20,
        choices=Gender.choices,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class VendorProfile(models.Model):
    class BusinessCategory(models.TextChoices):
        ELECTRONICS = "ELECTRONICS", "Electronics"
        FASHION = "FASHION", "Fashion & Apparel"
        HOME = "HOME", "Home & Kitchen"
        BEAUTY = "BEAUTY", "Beauty & Personal Care"
        GROCERY = "GROCERY", "Grocery & Food"
        SPORTS = "SPORTS", "Sports & Fitness"
        BOOKS = "BOOKS", "Books & Stationery"
        TOYS = "TOYS", "Toys & Games"
        JEWELRY = "JEWELRY", "Jewelry & Accessories"
        AUTOMOTIVE = "AUTOMOTIVE", "Automotive"
        PET = "PET", "Pet Supplies"
        HEALTH = "HEALTH", "Health & Wellness"
        BABY = "BABY", "Baby Products"
        FURNITURE = "FURNITURE", "Furniture"
        OTHER = "OTHER", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='vendor_profile',
    )
    full_name = models.CharField(max_length=255, blank=True, null=True)
    business_name = models.CharField(max_length=255, blank=True, null=True)
    business_address = models.TextField(blank=True, null=True)
    gst_number = models.CharField(max_length=100, blank=True, null=True)
    address_proof = models.FileField(
        upload_to='address_proofs/',
        blank=True,
        null=True
    )
    address = models.TextField(blank=True, null=True)
    business_category = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        choices=BusinessCategory.choices,
    )
    verification_status = models.CharField(
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )


class UserAddress(models.Model):
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='addresses'
    )
    full_name = models.CharField(max_length=255)
    phone_number = PhoneNumberField()
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.address_line1}, {self.city}, {self.state}, {self.country}"