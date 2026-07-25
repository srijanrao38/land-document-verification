import datetime
import jwt
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserProfile

JWT_SECRET = getattr(settings, "SECRET_KEY", "landguard-secret-jwt-key")
JWT_ALGORITHM = "HS256"


def generate_jwt_token(user: User, profile: UserProfile) -> str:
    payload = {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "role": profile.role,
        "full_name": profile.full_name or user.get_full_name() or user.username,
        "official_id": profile.official_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except Exception:
        return None


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = request.data.get("username", "").strip()
        password = request.data.get("password", "").strip()
        email = request.data.get("email", "").strip()
        role = request.data.get("role", "lawyer").strip()
        full_name = request.data.get("full_name", "").strip()
        official_id = request.data.get("official_id", "").strip()

        if not username or not password:
            return Response(
                {"detail": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if role not in ("lawyer", "sub_registrar"):
            role = "lawyer"

        if User.objects.filter(username__iexact=username).exists():
            return Response(
                {"detail": f"Username '{username}' is already registered."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Create Django User
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=full_name.split()[0] if full_name else "",
            last_name=" ".join(full_name.split()[1:]) if full_name and len(full_name.split()) > 1 else "",
        )

        # Generate default official ID if not provided
        if not official_id:
            official_id = f"LAW-{user.id:04d}" if role == "lawyer" else f"REG-{user.id:04d}"

        # Create Profile
        profile = UserProfile.objects.create(
            user=user,
            role=role,
            full_name=full_name or username,
            official_id=official_id,
        )

        token = generate_jwt_token(user, profile)

        return Response(
            {
                "token": token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": profile.role,
                    "full_name": profile.full_name,
                    "official_id": profile.official_id,
                },
                "message": "User registered successfully",
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = request.data.get("username", "").strip()
        password = request.data.get("password", "").strip()

        if not username or not password:
            return Response(
                {"detail": "Please provide both username and password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(username=username, password=password)
        if not user:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Fetch or create UserProfile
        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "role": "lawyer",
                "full_name": user.get_full_name() or user.username,
                "official_id": f"LAW-{user.id:04d}",
            },
        )

        token = generate_jwt_token(user, profile)

        return Response(
            {
                "token": token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": profile.role,
                    "full_name": profile.full_name or user.username,
                    "official_id": profile.official_id,
                },
            },
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

        if not token:
            return Response({"detail": "Authorization token missing."}, status=status.HTTP_401_UNAUTHORIZED)

        decoded = decode_jwt_token(token)
        if not decoded:
            return Response({"detail": "Invalid or expired token."}, status=status.HTTP_401_UNAUTHORIZED)

        user = User.objects.filter(id=decoded.get("user_id")).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        profile = getattr(user, "profile", None)
        role = profile.role if profile else "lawyer"
        full_name = profile.full_name if profile else user.username
        official_id = profile.official_id if profile else f"USER-{user.id}"

        return Response(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": role,
                "full_name": full_name,
                "official_id": official_id,
            }
        )
