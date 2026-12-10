from base64 import b64encode

from django.urls import reverse
from rest_framework.test import APITestCase

from .models import User


class UserAPITests(APITestCase):
    def setUp(self):
        self.payload = {
            "first_name": "Asha",
            "last_name": "Shah",
            "email": "Asha@example.com",
            "phone": "+919000000001",
            "password": "green-satellite-47!",
        }

    def test_registration_hashes_password_and_allows_email_authentication(self):
        response = self.client.post(reverse("user-list"), self.payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("password", response.data)
        user = User.objects.get(pk=response.data["id"])
        self.assertEqual(user.email, "asha@example.com")
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertFalse(user.is_staff)

        credentials = f'{self.payload["email"]}:{self.payload["password"]}'
        self.client.credentials(HTTP_AUTHORIZATION=f"Basic {b64encode(credentials.encode()).decode()}")
        response = self.client.get(reverse("user-detail", args=[user.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("password", response.data)

    def test_details_require_authentication_and_hide_other_accounts(self):
        user = User.objects.create_user(**self.payload)
        other = User.objects.create_user(
            **(self.payload | {"email": "other@example.com", "phone": "+919000000002"})
        )
        url = reverse("user-detail", args=[other.pk])
        self.assertEqual(self.client.get(url).status_code, 401)
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(reverse("user-list")).status_code, 405)

    def test_registration_rejects_duplicate_identity_and_invalid_input(self):
        User.objects.create_user(**self.payload)
        url = reverse("user-list")
        duplicate = self.payload | {"email": "ASHA@EXAMPLE.COM"}
        response = self.client.post(url, duplicate, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.data), {"email", "phone"})

        invalid = self.payload | {"email": "invalid", "phone": "invalid"}
        response = self.client.post(url, invalid, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.data), {"email", "phone"})

        weak_password = self.payload | {
            "email": "other@example.com", "phone": "+919000000002", "password": "123"
        }
        response = self.client.post(url, weak_password, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
