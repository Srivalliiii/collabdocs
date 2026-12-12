from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from ..models import WorkspaceMember
from ..services import create_workspace

User = get_user_model()


class WorkspaceUpdateTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="owner@example.com", phone="1000")
        cls.admin = User.objects.create_user(email="admin@example.com", phone="1001")
        cls.viewer = User.objects.create_user(email="viewer@example.com", phone="1002")
        cls.outsider = User.objects.create_user(email="outsider@example.com", phone="1003")
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering", description="Original")
        cls.other_workspace = create_workspace(owner=cls.outsider, name="Other workspace")
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.admin, role=WorkspaceMember.Role.ADMIN
        )
        cls.viewer_membership = WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.viewer, role=WorkspaceMember.Role.VIEWER
        )
        cls.workspace_url = reverse("workspace-detail", args=[cls.workspace.pk])
        cls.member_url = reverse(
            "workspace-member-detail", args=[cls.workspace.pk, cls.viewer_membership.pk]
        )

    def test_only_workspace_admins_can_patch_workspace_details(self):
        for user, expected_status in ((self.viewer, 403), (self.outsider, 404)):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                response = self.client.patch(self.workspace_url, {"name": "Denied"}, format="json")
                self.assertEqual(response.status_code, expected_status)

        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            self.workspace_url,
            {"name": "Platform", "owner": self.outsider.pk, "is_active": False},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["member_count"], 3)
        self.workspace.refresh_from_db()
        self.assertEqual(self.workspace.name, "Platform")
        self.assertEqual(self.workspace.description, "Original")
        self.assertEqual(self.workspace.owner, self.owner)
        self.assertTrue(self.workspace.is_active)
        response = self.client.patch(self.workspace_url, {"description": "New description"}, format="json")
        self.assertEqual(response.data["description"], "New description")

    def test_role_patch_changes_access_but_preserves_membership_identity(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            self.member_url, {"role": "editor", "user": self.outsider.pk}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["id"], str(self.viewer.pk))
        self.viewer_membership.refresh_from_db()
        self.assertEqual(self.viewer_membership.role, WorkspaceMember.Role.EDITOR)
        self.assertEqual(self.workspace.members.count(), 3)

        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("document-list"),
            {"workspace": self.workspace.pk, "title": "Editor draft", "content": "Draft"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)

    def test_role_patch_checks_parent_workspace_role_and_owner(self):
        for user, expected_status in ((self.viewer, 403), (self.outsider, 404)):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                response = self.client.patch(self.member_url, {"role": "admin"}, format="json")
                self.assertEqual(response.status_code, expected_status)

        self.client.force_authenticate(self.admin)
        other_membership = self.other_workspace.members.get(user=self.outsider)
        wrong_parent_url = reverse(
            "workspace-member-detail", args=[self.workspace.pk, other_membership.pk]
        )
        self.assertEqual(
            self.client.patch(wrong_parent_url, {"role": "editor"}, format="json").status_code, 404
        )
        owner_membership = self.workspace.members.get(user=self.owner)
        owner_url = reverse("workspace-member-detail", args=[self.workspace.pk, owner_membership.pk])
        response = self.client.patch(owner_url, {"role": "viewer"}, format="json")
        self.assertEqual(response.status_code, 400)
        owner_membership.refresh_from_db()
        self.assertEqual(owner_membership.role, WorkspaceMember.Role.ADMIN)
        response = self.client.patch(self.member_url, {"role": "superuser"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_inactive_workspace_rejects_both_updates(self):
        self.workspace.is_active = False
        self.workspace.save(update_fields=["is_active"])
        self.client.force_authenticate(self.owner)
        self.assertEqual(
            self.client.patch(self.workspace_url, {"name": "Denied"}, format="json").status_code, 403
        )
        self.assertEqual(
            self.client.patch(self.member_url, {"role": "editor"}, format="json").status_code, 403
        )
