"""Client self sign-up rules."""
import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from tickets.models import Client

from .models import User

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class SignupError(Exception):
    """Carries field errors, e.g. {"email": "..."}."""

    def __init__(self, errors):
        super().__init__("Please fix the highlighted fields.")
        self.errors = errors


@transaction.atomic
def register_client(name, email, phone, address, password):
    """Create a client login and its Client record in one step.

    Security: if staff already created a Client record with this email, we do
    NOT attach the new login to it. There is no email verification in v1, so
    anyone could otherwise type a client's email and see their tickets. Those
    clients get their login from the service team instead.
    """
    name = (name or "").strip()
    email = (email or "").strip().lower()
    phone = (phone or "").strip()
    address = (address or "").strip()
    errors = {}

    if len(name) < 2:
        errors["name"] = "Enter your full name."
    if not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email."
    elif User.objects.filter(email__iexact=email).exists():
        errors["email"] = "An account with this email already exists. Log in instead."
    elif Client.objects.filter(email__iexact=email).exists():
        errors["email"] = (
            "We already have this email on file. Please contact our service team "
            "and we will send you your login."
        )
    if len(re.sub(r"\D", "", phone)) < 10:
        errors["phone"] = "Enter a phone number with at least 10 digits."
    if len(address) < 5:
        errors["address"] = "Enter the address where your system is installed."
    try:
        validate_password(password or "")
    except ValidationError as e:
        errors["password"] = " ".join(e.messages)

    if errors:
        raise SignupError(errors)

    user = User.objects.create_user(email, password, name=name, role=User.Role.CLIENT)
    Client.objects.create(name=name, email=email, phone=phone, address=address, user=user)
    return user
