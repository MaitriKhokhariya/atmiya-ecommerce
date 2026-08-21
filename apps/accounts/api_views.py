from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import login, logout, authenticate
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers as drf_serializers

from apps.accounts.models import User, Address
from apps.accounts.serializers import UserSerializer, RegisterSerializer, AddressSerializer
from apps.accounts.selectors import get_user_addresses

_LOGIN_REQUEST_SCHEMA = inline_serializer(
    name="LoginRequest",
    fields={
        "email": drf_serializers.EmailField(),
        "password": drf_serializers.CharField(),
    },
)

class APIRegisterView(generics.CreateAPIView):
    """
    API endpoint for user registration (Customer or Vendor).
    """
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    @extend_schema(summary="Register a new user (Customer or Vendor)")
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class APILoginView(APIView):
    """
    API endpoint to authenticate user and establish a session.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=_LOGIN_REQUEST_SCHEMA,
        responses={200: UserSerializer, 401: None},
        summary="Authenticate user with email and password",
        tags=["auth"],
    )
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        if not email or not password:
            return Response(
                {"error": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(request, email=email, password=password)
        if user is not None:
            if not user.is_active:
                return Response({"error": "Account is disabled."}, status=status.HTTP_403_FORBIDDEN)
            login(request, user)
            return Response(UserSerializer(user).data)
        return Response({"error": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)


class APILogoutView(APIView):
    """
    API endpoint to logout the authenticated user.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Sign out authenticated user",
        request=None,
        responses={200: {"type": "object", "properties": {"message": {"type": "string"}}}},
        tags=["auth"],
    )
    def post(self, request):
        logout(request)
        return Response({"message": "Successfully logged out."})


class APIUserProfileView(generics.RetrieveUpdateAPIView):
    """
    API endpoint to retrieve and update the authenticated user's profile.
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class APIAddressListCreateView(generics.ListCreateAPIView):
    """
    API endpoint to list all addresses or create a new address.
    """
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return get_user_addresses(self.request.user)


class APIAddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API endpoint to retrieve, update, or delete a specific address.
    """
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
