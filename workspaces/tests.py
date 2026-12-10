from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from common.permissions import (
    CanEditWorkspace,
    IsWorkspaceAdmin,
    IsWorkspaceMember,
    scope_to_workspaces,
)
from documents.models import Document

from .models import Workspace, WorkspaceMember
from .services import create_workspace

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
