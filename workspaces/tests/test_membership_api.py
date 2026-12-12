from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import TransactionTestCase
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from ..membership_serializers import WorkspaceMemberCreateSerializer
from ..models import WorkspaceMember
from ..services import create_workspace

User = get_user_model()


class WorkspaceMembershipAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="owner@example.com", phone="1000", first_name="Alex", last_name="Owner"
        )
        cls.editor = User.objects.create_user(email="editor@example.com", phone="1001")
        cls.viewer = User.objects.create_user(email="viewer@example.com", phone="1002")
        cls.outsider = User.objects.create_user(email="staff@example.com", phone="1003", is_staff=True)
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")
        create_workspace(owner=cls.outsider, name="Other workspace")
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.editor, role=WorkspaceMember.Role.EDITOR
        )
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.viewer, role=WorkspaceMember.Role.VIEWER
        )
        cls.url = reverse("workspace-members", args=[cls.workspace.pk])

    def test_members_can_list_only_their_workspace_members(self):
        for user in (self.owner, self.editor, self.viewer):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                with self.assertNumQueries(3):
                    response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                members = response.json()
                self.assertEqual(
                    [(member["user"]["id"], member["role"]) for member in members],
                    [
                        (str(self.owner.pk), "admin"),
                        (str(self.editor.pk), "editor"),
                        (str(self.viewer.pk), "viewer"),
                    ],
                )
                self.assertEqual(
                    members[0]["user"], {"id": str(self.owner.pk), "display_name": "Alex Owner"}
                )

    def test_only_workspace_admin_can_add_members(self):
        data = {"user": str(self.outsider.pk), "role": "viewer"}
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.post(self.url, data, format="json").status_code, 401)

        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, data, format="json").status_code, 404)

        for user in (self.editor, self.viewer):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                self.assertEqual(self.client.post(self.url, data, format="json").status_code, 403)

        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["user"]["id"], str(self.outsider.pk))
        self.assertEqual(self.workspace.members.get(user=self.outsider).role, "viewer")

    def test_invalid_members_are_rejected(self):
        self.client.force_authenticate(self.owner)
        for data, field in (
            ({"user": "invalid", "role": "editor"}, "user"),
            ({"user": str(uuid4()), "role": "editor"}, "user"),
            ({"user": str(self.outsider.pk), "role": "superuser"}, "role"),
            ({"user": str(self.outsider.pk)}, "role"),
        ):
            with self.subTest(data=data):
                response = self.client.post(self.url, data, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_inactive_workspace_is_read_only(self):
        self.workspace.is_active = False
        self.workspace.save(update_fields=["is_active"])
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        response = self.client.post(
            self.url, {"user": str(self.outsider.pk), "role": "viewer"}, format="json"
        )
        self.assertEqual(response.status_code, 403)


class WorkspaceMembershipConcurrencyTests(TransactionTestCase):
    def test_concurrent_requests_create_one_membership_and_return_conflict(self):
        if connection.vendor != "postgresql":
            self.skipTest("Concurrent inserts and constraint names require PostgreSQL.")

        owner = User.objects.create_user(email="race-owner@example.com", phone="2000")
        invitee = User.objects.create_user(email="race-invitee@example.com", phone="2001")
        workspace = create_workspace(owner=owner, name="Concurrency check")
        url = reverse("workspace-members", args=[workspace.pk])
        barrier = Barrier(2)
        original_create = WorkspaceMemberCreateSerializer.create

        def synchronized_create(serializer, validated_data):
            barrier.wait(timeout=10)
            return original_create(serializer, validated_data)

        def add_member():
            client = APIClient()
            client.force_authenticate(owner)
            try:
                return client.post(
                    url, {"user": str(invitee.pk), "role": "editor"}, format="json"
                ).status_code
            finally:
                connections.close_all()

        with patch.object(WorkspaceMemberCreateSerializer, "create", synchronized_create):
            with ThreadPoolExecutor(max_workers=2) as executor:
                requests = [executor.submit(add_member), executor.submit(add_member)]
                self.assertCountEqual([request.result(timeout=15) for request in requests], [201, 409])

        self.assertEqual(workspace.members.filter(user=invitee).count(), 1)
        client = APIClient()
        client.force_authenticate(owner)
        response = client.post(url, {"user": str(invitee.pk), "role": "viewer"}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(workspace.members.get(user=invitee).role, "editor")
