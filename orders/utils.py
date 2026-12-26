import secrets
from django.utils import timezone

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456987"
PREFIX = "DDS"
SUFFIX_LEN = 6


def generate_order_number() -> str:
    date = timezone.now().strftime("%Y%m%d")
    suffix = "".join(secrets.choice(ALPHABET) for _ in range(SUFFIX_LEN))
    return f"{PREFIX}-{date}-{suffix}"
