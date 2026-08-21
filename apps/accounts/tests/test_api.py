from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from apps.accounts.models import User, Address

class AccountAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="apiuser@example.com",
            password="ApiPassword123!",
            first_name="Anita",
            last_name="Roy",
        )

    def test_api_register_customer(self):
        url = reverse("accounts:api_register")
        data = {
            "email": "newapi@example.com",
            "password": "Password12345!",
            "first_name": "Vikram",
            "last_name": "Sethi",
            "role": "CUSTOMER",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["email"], "newapi@example.com")

    def test_api_login(self):
        url = reverse("accounts:api_login")
        data = {
            "email": "apiuser@example.com",
            "password": "ApiPassword123!",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "apiuser@example.com")

    def test_api_address_crud(self):
        self.client.login(email="apiuser@example.com", password="ApiPassword123!")
        url = reverse("accounts:api_address_list_create")
        
        # Create address
        create_data = {
            "full_name": "Anita Roy Office",
            "phone_number": "9876543210",
            "address_line_1": "Level 4, Cyber Towers",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500081",
            "country": "India",
            "address_type": "SHIPPING",
            "is_default": True,
        }
        response = self.client.post(url, create_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        address_id = response.data["id"]

        # List addresses
        list_response = self.client.get(url)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data["results"]), 1)
