from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from .models import User
from .services import SignupError, register_client


class UserSerializer(serializers.ModelSerializer):
    client_id = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "name", "role", "client_id"]

    def get_client_id(self, user):
        profile = getattr(user, "client_profile", None)
        return profile.id if profile else None




def _text(value):
    return value if isinstance(value, str) else ""


# Public endpoints ignore any token the browser still holds (e.g. one from before
# the database was reset): otherwise a stale token would block logging in.
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
def login(request):
    email = _text(request.data.get("email")).strip().lower()
    password = _text(request.data.get("password"))
    user = authenticate(request, email=email, password=password)
    if user is None or not user.is_active:
        return Response({"detail": "Wrong email or password."}, status=400)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"ok": True})


@api_view(["GET"])
def me(request):
    return Response(UserSerializer(request.user).data)


login.cls.throttle_scope = "auth"


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
def signup(request):
    """Client self sign-up. Staff accounts are still created by an admin."""
    d = request.data
    try:
        user = register_client(*(_text(d.get(k)) for k in ("name", "email", "phone", "address", "password")))
    except SignupError as e:
        return Response({"detail": str(e), "errors": e.errors}, status=400)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data}, status=201)


signup.cls.throttle_scope = "auth"


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def demo_accounts(request):
    """Demo logins for the login page. Empty unless DEMO_MODE is on and they exist."""
    if not settings.DEMO_MODE:
        return Response({"enabled": False, "accounts": []})
    existing = set(User.objects.filter(email__in=[a[0] for a in DEMO_ACCOUNTS]).values_list("email", flat=True))
    return Response({
        "enabled": True,
        "password": DEMO_PASSWORD,
        "accounts": [
            {"email": e, "name": n, "role": r, "hint": h}
            for e, n, r, h in DEMO_ACCOUNTS if e in existing
        ],
    })
