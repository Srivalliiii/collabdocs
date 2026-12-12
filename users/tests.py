from base64 import b64encode

from django.contrib.auth.models import Permission
from django.test import TestCase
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

    def test_profile_patch_only_changes_profile_fields(self):
        user = User.objects.create_user(**self.payload)
        url = reverse("user-detail", args=[user.pk])
        self.assertEqual(self.client.patch(url, {"first_name": "Updated"}, format="json").status_code, 401)
        self.client.force_authenticate(user)
        response = self.client.patch(
            url,
            {
                "first_name": "Updated",
                "phone": "+919000000099",
                "email": "ignored@example.com",
                "password": "ignored",
                "is_staff": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertNotIn("password", response.data)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.last_name, self.payload["last_name"])
        self.assertEqual(user.phone, "+919000000099")
        self.assertEqual(user.email, "asha@example.com")
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertFalse(user.is_staff)
        self.assertEqual(self.client.put(url, {"first_name": "Full update"}, format="json").status_code, 405)

    def test_profile_patch_rejects_other_accounts_and_duplicate_phones(self):
        user = User.objects.create_user(**self.payload)
        staff = User.objects.create_user(
            email="staff@example.com", phone="+919000000002", is_staff=True
        )
        url = reverse("user-detail", args=[user.pk])
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.patch(url, {"first_name": "Denied"}, format="json").status_code, 404)
        self.client.force_authenticate(user)
        response = self.client.patch(url, {"phone": staff.phone}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.data)
        user.refresh_from_db()
        self.assertEqual(user.phone, self.payload["phone"])


class UserAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            email="admin@example.com", first_name="Asha", last_name="Shah", phone="+919000000003"
        )
        cls.staff = User.objects.create_user(
            email="staff@example.com", first_name="Dev", last_name="Shah",
            phone="+919000000004", is_staff=True,
        )

    def test_superuser_can_create_and_open_an_account(self):
        self.client.force_login(self.admin)
        password = "green-satellite-47!"
        response = self.client.post(reverse("admin:users_user_add"), {
            "email": "New.User@Example.com",
            "first_name": "New",
            "last_name": "User",
            "phone": "+919000000005",
            "password1": password,
            "password2": password,
        })
        self.assertEqual(response.status_code, 302)

        user = User.objects.get(email="new.user@example.com")
        self.assertTrue(user.check_password(password))
        page = self.client.get(reverse("admin:users_user_change", args=[user.pk]))
        self.assertContains(page, user.email)
        self.assertNotContains(page, password)

    def test_staff_with_user_permissions_cannot_open_account_admin(self):
        permissions = Permission.objects.filter(
            content_type__app_label="users", content_type__model="user"
        )
        self.staff.user_permissions.add(*permissions)
        self.client.force_login(self.staff)
        for url in (
            reverse("admin:users_user_changelist"),
            reverse("admin:users_user_add"),
            reverse("admin:users_user_change", args=[self.staff.pk]),
            reverse("admin:users_user_delete", args=[self.staff.pk]),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
