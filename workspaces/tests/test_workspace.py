from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.test import APIRequestFactory, APITestCase

from common.permissions import (
    CanEditWorkspace,
    IsWorkspaceAdmin,
    IsWorkspaceMember,
    scope_to_workspaces,
)
from documents.models import Document

from ..models import Workspace, WorkspaceMember
from ..serializers import WorkspaceSerializer
from ..services import create_workspace

User = get_user_model()


class WorkspaceRoleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="owner@example.com", phone="1000")
        cls.editor = User.objects.create_user(email="editor@example.com", phone="1001")
        cls.viewer = User.objects.create_user(email="viewer@example.com", phone="1002")
        cls.staff = User.objects.create_user(email="staff@example.com", phone="1003", is_staff=True)
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")
        cls.other_workspace = create_workspace(owner=cls.viewer, name="Marketing")
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.editor, role=WorkspaceMember.Role.EDITOR
        )
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.viewer, role=WorkspaceMember.Role.VIEWER
        )
        cls.document = Document.objects.create(workspace=cls.workspace, title="Design", content="Draft")
        cls.other_document = Document.objects.create(
            workspace=cls.other_workspace, title="Campaign", content="Draft"
        )

    def check_permission(self, permission, method, user, obj):
        request = APIRequestFactory().generic(method, "/")
        request.user = user
        return permission.has_permission(request, None) and permission.has_object_permission(
            request, None, obj
        )

    def test_membership_controls_reads_edits_and_admin_actions(self):
        for user, can_read, can_edit, can_admin in (
            (self.owner, True, True, True),
            (self.editor, True, True, False),
            (self.viewer, True, False, False),
            (self.staff, False, False, False),
            (AnonymousUser(), False, False, False),
        ):
            with self.subTest(user=user):
                self.assertEqual(
                    self.check_permission(IsWorkspaceMember(), "GET", user, self.document), can_read
                )
                self.assertFalse(
                    self.check_permission(IsWorkspaceMember(), "POST", user, self.workspace)
                )
                self.assertEqual(
                    self.check_permission(CanEditWorkspace(), "PUT", user, self.document), can_edit
                )
                self.assertEqual(
                    self.check_permission(IsWorkspaceAdmin(), "POST", user, self.workspace), can_admin
                )

        self.assertTrue(
            self.check_permission(IsWorkspaceAdmin(), "POST", self.viewer, self.other_workspace)
        )

    def test_scope_filters_results_by_membership_and_role(self):
        documents = Document.objects.all()
        self.assertQuerySetEqual(scope_to_workspaces(documents, self.editor), [self.document])
        self.assertQuerySetEqual(scope_to_workspaces(documents, self.staff), [])
        self.assertQuerySetEqual(scope_to_workspaces(documents, AnonymousUser()), [])
        self.assertQuerySetEqual(
            scope_to_workspaces(documents, self.viewer, roles=(WorkspaceMember.Role.ADMIN,)),
            [self.other_document],
        )
        self.assertQuerySetEqual(
            scope_to_workspaces(Workspace.objects.all(), self.owner, workspace_lookup="pk"),
            [self.workspace],
        )

    def test_inactive_workspace_allows_reads_but_blocks_mutations(self):
        self.workspace.is_active = False
        self.workspace.save(update_fields=["is_active"])

        self.assertTrue(self.check_permission(IsWorkspaceMember(), "GET", self.viewer, self.workspace))
        self.assertTrue(self.check_permission(IsWorkspaceAdmin(), "GET", self.owner, self.workspace))
        self.assertFalse(self.check_permission(IsWorkspaceAdmin(), "POST", self.owner, self.workspace))
        self.assertFalse(self.check_permission(CanEditWorkspace(), "PUT", self.editor, self.workspace))

    def test_workspace_creation_rolls_back_if_admin_membership_fails(self):
        self.assertEqual(self.workspace.members.get(user=self.owner).role, WorkspaceMember.Role.ADMIN)
        with patch("workspaces.services.WorkspaceMember.objects.create", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                create_workspace(owner=self.owner, name="Rolled back")
        self.assertFalse(Workspace.objects.filter(name="Rolled back").exists())


class WorkspaceSerializerTests(SimpleTestCase):
    def test_rejects_whitespace_only_name(self):
        serializer = WorkspaceSerializer(data={"name": "   "})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(
            str(serializer.errors["name"][0]),
            "Workspace name cannot be blank.",
        )

    def test_trims_surrounding_whitespace(self):
        serializer = WorkspaceSerializer(data={"name": "  College Project  "})

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["name"], "College Project")

    def test_client_cannot_set_owner_or_active_status(self):
        serializer = WorkspaceSerializer(
            data={
                "name": "College Project",
                "owner": "client-supplied-owner",
                "is_active": False,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertNotIn("owner", serializer.validated_data)
        self.assertNotIn("is_active", serializer.validated_data)

    def test_name_length_matches_workspace_schema(self):
        self.assertTrue(WorkspaceSerializer(data={"name": "x" * 255}).is_valid())
        serializer = WorkspaceSerializer(data={"name": "x" * 256})
        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)


class WorkspaceAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="api-owner@example.com", phone="2000")
        cls.viewer = User.objects.create_user(email="api-viewer@example.com", phone="2001")
        cls.outsider = User.objects.create_user(email="api-outsider@example.com", phone="2002")
        cls.workspace = create_workspace(owner=cls.owner, name="API workspace")
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.viewer, role=WorkspaceMember.Role.VIEWER
        )

    def test_post_uses_authenticated_owner_and_creates_admin_membership(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("workspace-list"),
            {"name": "x" * 255, "owner": self.outsider.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        workspace = Workspace.objects.get(pk=response.data["id"])
        self.assertEqual(workspace.owner, self.owner)
        membership = workspace.members.get()
        self.assertEqual(membership.user, self.owner)
        self.assertEqual(membership.role, WorkspaceMember.Role.ADMIN)

    def test_viewer_can_retrieve_workspace_and_member_count(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.get(reverse("workspace-detail", args=[self.workspace.pk]))
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["member_count"], 2)

    def test_nonmember_receives_not_found(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("workspace-detail", args=[self.workspace.pk]))
        self.assertEqual(response.status_code, 404)

    def test_post_requires_authentication(self):
        response = self.client.post(reverse("workspace-list"), {"name": "Workspace"}, format="json")
        self.assertEqual(response.status_code, 401)
