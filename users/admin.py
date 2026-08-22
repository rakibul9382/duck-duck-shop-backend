from django.contrib import admin
from .models import CustomerProfile, VendorProfile, CustomUser, UserAddress
# Register your models here.

admin.site.register(CustomUser)
admin.site.register(CustomerProfile)
admin.site.register(VendorProfile)
admin.site.register(UserAddress)