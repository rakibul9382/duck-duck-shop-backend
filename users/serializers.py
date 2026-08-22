from rest_framework import serializers
from .models import (
    CustomUser,
    VendorProfile,
    CustomerProfile,
    UserAddress,
)
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.core.cache import cache

class CustomerSignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=True
    )

    class Meta:
        model = CustomUser
        fields = [
            'first_name',
            'last_name',
            'email',
            'password',
            'confirm_password',
            'phone_number'
        ]
        extra_kwargs = {
            'email': {
                'required': True,
                'allow_blank': False,
            }
        }

    def validate(self, attrs):
        password = attrs.get('password')
        confirm_password = attrs.get('confirm_password')
        if password != confirm_password:
            raise serializers.ValidationError({
                'confirm_password': 'Confirm password does not match.'
            })
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        validated_data['is_customer'] = True
        validated_data['is_vendor'] = False
        with transaction.atomic():
            validated_data['username'] = validated_data['email']
            user = CustomUser.objects.create_user(**validated_data)
            CustomerProfile.objects.create(user=user)
        return user


class VendorSignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )
    confirm_password = serializers.CharField(write_only=True, required=True)
    address_proof = serializers.FileField(
        source='vendor_profile.address_proof',
        write_only=True,
        required=True,
    )
    business_category = serializers.ChoiceField(
        choices=VendorProfile.BusinessCategory.choices,
        source='vendor_profile.business_category',
        write_only=True,
        required=True
    )
    business_name = serializers.CharField(
        source='vendor_profile.business_name',
        write_only=True,
        required=True
    )
    gst_number = serializers.CharField(
        source='vendor_profile.gst_number',
        write_only=True,
        required=True,
        allow_blank=False
    )
    address = serializers.CharField(
        source='vendor_profile.address',
        write_only=True,
        required=False,
        allow_blank=True
    )

    class Meta:
        model = CustomUser
        fields = [
            'email',
            'password',
            'first_name',
            'last_name',
            'confirm_password',
            'phone_number',
            'business_name',
            'gst_number',
            'business_category',
            'address',
            'address_proof',
        ]
        extra_kwargs = {
                    'email': {
                        'required': True,
                        'allow_blank': False,
                    }
                }

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                {
                    'confirm_password': 'Confirm password does not match.'
                }
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        validated_data['is_customer'] = True
        validated_data['is_vendor'] = True
        vendor_profile_data = validated_data.pop('vendor_profile', {})
        with transaction.atomic():
            validated_data['username'] = validated_data['email']
            user = CustomUser.objects.create_user(**validated_data)
            VendorProfile.objects.create(
                user=user,
                business_name=vendor_profile_data.get('business_name'),
                gst_number=vendor_profile_data.get('gst_number'),
                business_category=vendor_profile_data.get('business_category'),
                address=vendor_profile_data.get('address'),
                address_proof=vendor_profile_data.get('address_proof'),
                verification_status=VendorProfile.VerificationStatus.PENDING,
            )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Add custom claims
        token['email'] = user.email
        token['is_customer'] = user.is_customer
        token['is_vendor'] = user.is_vendor
        return token


class UserProfileSerializer(serializers.ModelSerializer):
    gender = serializers.CharField(source='customer_profile.gender', allow_blank=True, required=False)
    dob = serializers.DateField(source='customer_profile.dob', allow_null=True, required=False)
    created_at = serializers.DateTimeField(source='customer_profile.created_at', read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone_number',
            'gender',
            'dob',
            'created_at',
            'role'
        ]
        extra_kwargs = {
            'full_name': {'read_only': True},
            'email': {'read_only': True},
            'created_at': {'read_only': True},
            'first_name': {'write_only': True},
            'last_name': {'write_only': True},
            'role': {'read_only': True},
        }

    def update(self, instance, validated_data):
        customer_profile_data = validated_data.pop('customer_profile', {})
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if customer_profile_data:
            if hasattr(instance, 'customer_profile'):
                profile = instance.customer_profile
            else:
                # Create it if it doesn't exist
                from .models import CustomerProfile # import your model
                profile = CustomerProfile(user=instance)
                
            for attr, value in customer_profile_data.items():
                setattr(profile, attr, value)
            profile.save()
        return instance


class UserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        fields = [
            'id',
            'full_name',
            'phone_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'country',
            'is_default'
        ]
        read_only_fields = ['id']

    def update(self, instance, validated_data):
        is_default = validated_data.get('is_default', instance.is_default)

        if is_default:
            UserAddress.objects.filter(user=instance.user).exclude(pk=instance.pk).update(is_default=False)

        return super().update(instance, validated_data)

    def create(self, validated_data):
        is_default = validated_data.get('is_default', False)
        user = validated_data.get('user') 

        if is_default and user:
            UserAddress.objects.filter(user=user).update(is_default=False)

        return super().create(validated_data)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only = True)
    new_password = serializers.CharField(validators=[validate_password], required=True, write_only = True)
    confirm_password = serializers.CharField(required=True, write_only = True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                {"confirm_password": "New passwords do not match."}
            )
        return attrs

    def update(self, instance, validated_data):
        user = instance
        if not user.check_password(validated_data['old_password']):
            raise serializers.ValidationError(
                {"old_password": "Your current password was entered incorrectly."}
            )
        if validated_data['old_password'] == validated_data['new_password']:
            raise serializers.ValidationError(
                {"new_password": "New password cannot be the same as your old password."}
            )
        user.set_password(validated_data['new_password'])
        user.save()
        return user


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    otp = serializers.CharField(required=True)
    new_password = serializers.CharField(validators=[validate_password], required=True, write_only=True)
    confirm_password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                {"confirm_password": "New passwords do not match."}
            )

        try:
            user = CustomUser.objects.get(email=attrs['email'])
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError(
                {"email": "Invalid email or OTP."}
            )

        if user.check_password(attrs['new_password']):
            raise serializers.ValidationError({
                "new_password": "Your new password cannot be the same as your old password."
            })

        cached_otp = cache.get(f"otp_{attrs['email']}")
        if cached_otp is None or str(cached_otp) != str(attrs['otp']):
            raise serializers.ValidationError({
                "otp": "Invalid or expired OTP."
            })

        self.context['user'] = user
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        # We check if the user exists, but we handle the error gently
        if not CustomUser.objects.filter(email=value).exists():
            # Security Note: It is best practice to NOT throw an error here.
            # Showing "Email not found" allows attackers to guess valid emails (User Enumeration).
            pass
        return value