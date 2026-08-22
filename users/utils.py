import random
from django.core.cache import cache
from django.contrib.auth.tokens import default_token_generator


def generate_otp(email: str) -> int:
    """Generate a 6-digit OTP."""
    otp = str(random.randint(100000, 999999))
    cache_key = f"otp_{email}"
    cache.set(cache_key, otp, timeout=300)  # Store OTP in cache for 5 minutes
    return otp


def generate_token(user):
    token = default_token_generator.make_token(user)
    cache_key = f"token_{user.id}"
    cache.set(cache_key, token, timeout=300)