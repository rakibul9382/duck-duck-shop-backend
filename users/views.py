# pyrefly: ignore [missing-import]
from django.core.cache import cache

# pyrefly: ignore [missing-import]
from rest_framework.views import APIView
from .permissions import IsCustomer
from users.models import CustomUser, UserAddress
from .serializers import (
    CustomTokenObtainPairSerializer,
    CustomerSignupSerializer,
    VendorSignupSerializer,
    CustomerProfileSerializer,
    UserAddressSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
)

from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from .tasks import send_email_task
from rest_framework_simplejwt.views import TokenObtainPairView
from .utils import generate_otp, generate_token
from rest_framework.generics import (
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
    ListCreateAPIView,
)
from rest_framework import status
from django.contrib.auth.tokens import default_token_generator

# Create your views here.


# Customer Signup View
class CustomerSignUp(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomerSignupSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()

            subject = "Welcome to shopHub!"
            first_name = serializer.validated_data.get("first_name", "Customer")
            last_name = serializer.validated_data.get("last_name", "")
            email = serializer.validated_data["email"]

            otp = generate_otp(email)

            message = f"""
            Hi {first_name} {last_name},

            Welcome to our store!

            Your account has been successfully created.
            Your One-Time Password (OTP) for account verification is: {otp}
            You can now browse products, add products to your cart, place orders, and 
            manage your profile.

            Thanks for joining us!

            Regards,
            E-Commerce Team
            """

            send_email_task.delay(
                subject=subject,
                message=message,
                from_email="skrakibulislam9623@gmail.com",
                recipient_list=[email],
            )

            return Response(
                {"message": "Customer created successfully", "data": serializer.data},
                status=201,
            )

        return Response(
            {"message": "Customer creation failed", "errors": serializer.errors},
            status=400,
        )


# Vendor signup view
class VendorSignUp(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VendorSignupSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            profile_data = serializer.validated_data.get("vendor_profile", {})
            first_name = serializer.validated_data.get("first_name")
            business_name = profile_data.get("business_name", "Your Business")
            gst_number = profile_data.get("gst_number", "N/A")
            business_category = profile_data.get("business_category", "N/A")
            email = serializer.validated_data["email"]

            subject = "Vendor Application Received - shopHub]"

            message = f"""
            Hi {first_name},

            Thank you for registering as a vendor with [Store Name].

            We have received your vendor application and business details.

            Business: {business_name}
            GST Number: {gst_number}
            Category: {business_category}

            Your application is currently under verification.

            You will receive another email once our team completes the verification process.

            Until your account is verified, some vendor features such as adding products and managing sales may remain unavailable.

            Regards,
            shopHub Team
            """
            send_email_task.delay(
                subject=subject,
                message=message,
                from_email="skrakibulislam9623@gmail.com",
                recipient_list=[email],
            )

            return Response(
                {"message": "Vendor created successfully", "data": serializer.data},
                status=201,
            )

        return Response(
            {"message": "Vendor creation failed", "errors": serializer.errors},
            status=400,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class VerifyUserView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")

        if not email or not otp:
            return Response({"message": "Email and OTP are required."}, status=400)

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response({"message": "User not found."}, status=404)

        cached_otp = cache.get(f"otp_{email}")
        if cached_otp is None or str(cached_otp) != str(otp):
            return Response({"message": "Invalid OTP."}, status=400)

        user.is_verify = True
        user.save()
        cache.delete(
            f"otp_{email}"
        )  # Remove OTP from cache after successful verification
        return Response({"message": "OTP verified successfully."}, status=200)


class ResendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response({"message": "Email is required."}, status=400)

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response({"message": "User not found."}, status=404)

        otp = generate_otp(email)

        subject = "Your One-Time Password (OTP) - shopHub"
        message = f"""
        Hi {user.first_name},

        Your new One-Time Password (OTP) for account verification is: {otp}

        Please use this OTP to verify your account. This OTP is valid for 5 minutes.

        Regards,
        shopHub Team
        """
        send_email_task.delay(
            subject=subject,
            message=message,
            from_email="skrakibulislam9623@gmail.com",
            recipient_list=[email],
        )
        return Response({"message": "OTP resent successfully."}, status=200)


class CustomerProfileView(RetrieveUpdateAPIView):
    permission_classes = [IsCustomer]
    serializer_class = CustomerProfileSerializer

    def get_object(self):
        return self.request.user


class UserAddressListCreateView(ListCreateAPIView):
    serializer_class = UserAddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # This is how you "show" the addresses.
        # It gets all addresses belonging to the logged-in user.
        return UserAddress.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # When creating a new address, automatically link it to the logged-in user
        serializer.save(user=self.request.user)


class UserAddressDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = UserAddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Even though we are targeting a specific ID, we still filter by user
        # This prevents User A from guessing User B's address ID and editing it!
        return UserAddress.objects.filter(user=self.request.user)


class UserPasswordChange(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, *args, **kwargs):
        serializer = ChangePasswordSerializer(instance=request.user, data=request.data)
        if serializer.is_valid():
            serializer.save()

            return Response(
                {"message": "Password updated successfully."},
                status=status.HTTP_200_OK,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ForgetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data["email"]
            user = CustomUser.objects.filter(email=email).first()
            if user:
                generate_token(user)
                otp = generate_otp(email)
                subject = "Your One-Time Password (OTP) - shopHub"
                message = f"""
                Hi {user.first_name},

                We received a request to reset your password for your [App/Company Name] account. 

                Use the verification code below to complete the process: {otp},

                This code is valid for 5 minutes. Do not share this code with anyone.

                If you did not request a password reset, please ignore this email or contact support immediately.

                Regards,
                shopHub Team
                """
                send_email_task.delay(
                    subject=subject,
                    message=message,
                    from_email="skrakibulislam9623@gmail.com",
                    recipient_list=[email],
                )

            # Always return this so we don't expose if the email exists or not
            return Response(
                {
                    "message": "If an account with that email exists, an OTP has been sent."
                },
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data["email"]
            new_password = serializer.validated_data["new_password"]
            user = serializer.context["user"]

            user.set_password(new_password)
            user.save()
            cache.delete(f"otp_{email}")

            return Response(
                {"message": "Password reset successfully."}, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
