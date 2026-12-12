from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, connections
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from audit_logs.models import AuditLog
from workspaces.models import WorkspaceMember
from workspaces.services import create_workspace

from ..models import Document, DocumentVersion
from ..services import create_document, update_document


def make_user(name, phone):
    return get_user_model().objects.create_user(email=f"{name}@example.com", phone=phone)


class DocumentServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = make_user("owner", "1000")
        cls.editor = make_user("editor", "1001")
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")

    def create_draft(self):
        return create_document(
            actor=self.owner, workspace=self.workspace, title="Design", content="Initial draft"
        )

    def test_create_saves_initial_snapshot_and_actor(self):
        document = self.create_draft()
        version = document.versions.get()
        self.assertEqual(document.created_by, self.owner)
        self.assertEqual(version.version_number, 1)
        self.assertEqual(version.content, document.content)
        self.assertEqual(version.saved_by, self.owner)

    def test_partial_model_save_snapshots_persisted_content(self):
        document = Document.objects.create(
            workspace=self.workspace, title="Original", content="Stored", created_by=self.owner
        )
        document.title = "Renamed"
        document.content = "Unsaved"
        document.save(update_fields=["title"], saved_by=self.editor)
        version = document.versions.get(version_number=2)
        self.assertEqual(version.content, "Stored")
        self.assertEqual(version.saved_by, self.editor)

    def test_create_rolls_back_if_snapshot_fails(self):
        with patch.object(DocumentVersion, "save", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.create_draft()

        self.assertFalse(Document.objects.exists())
        self.assertFalse(DocumentVersion.objects.exists())
        self.assertFalse(AuditLog.objects.exists())

    def test_update_appends_snapshot_and_preserves_original(self):
        document = self.create_draft()
        update_document(
            actor=self.editor, document_id=document.pk, title="Design v2",
            content="Revised draft", status=Document.Status.PUBLISHED,
        )
        document.refresh_from_db()

        self.assertEqual(document.created_by, self.owner)
        self.assertEqual(document.title, "Design v2")
        self.assertEqual(document.content, "Revised draft")
        self.assertEqual(document.status, Document.Status.PUBLISHED)
        self.assertEqual(
            list(document.versions.order_by("version_number").values_list(
                "version_number", "content", "saved_by_id"
            )),
            [(1, "Initial draft", self.owner.pk), (2, "Revised draft", self.editor.pk)],
        )
        self.assertCountEqual(
            AuditLog.objects.filter(model_name="Document", object_id=str(document.pk))
            .values_list("action", "actor_id"),
            [
                (AuditLog.Action.CREATED, self.owner.pk),
                (AuditLog.Action.UPDATED, self.owner.pk),
            ],
        )

    def test_audit_failure_rolls_back_document_writes(self):
        document = self.create_draft()
        with patch.object(AuditLog, "save", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.create_draft()
            with self.assertRaises(IntegrityError):
                update_document(
                    actor=self.editor, document_id=document.pk, title="Failed update", content="New"
                )

        document.refresh_from_db()
        self.assertEqual(document.title, "Design")
        self.assertEqual(document.content, "Initial draft")
        self.assertEqual(Document.objects.count(), 1)
        self.assertEqual(DocumentVersion.objects.count(), 1)
        self.assertEqual(AuditLog.objects.get().action, AuditLog.Action.CREATED)

    def test_update_rolls_back_if_snapshot_fails(self):
        document = self.create_draft()
        audit_rows = AuditLog.objects.filter(
            model_name="Document",
            object_id=str(document.pk),
        )
        self.assertEqual(
            list(audit_rows.values_list("action", flat=True)),
            [AuditLog.Action.CREATED],
        )

        with patch.object(DocumentVersion, "save", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                update_document(
                    actor=self.editor,
                    document_id=document.pk,
                    title="Failed update",
                    content="Should disappear",
                    status=Document.Status.PUBLISHED,
                )

        document.refresh_from_db()
        self.assertEqual(document.title, "Design")
        self.assertEqual(document.content, "Initial draft")
        self.assertEqual(document.status, Document.Status.DRAFT)
        self.assertEqual(document.versions.get().version_number, 1)
        self.assertEqual(
            list(audit_rows.values_list("action", flat=True)),
            [AuditLog.Action.CREATED],
        )


@skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locking")
class DocumentConcurrencyTests(TransactionTestCase):
    def test_concurrent_updates_append_consecutive_versions(self):
        owner = make_user("owner", "1000")
        workspace = create_workspace(owner=owner, name="Engineering")
        document = create_document(
            actor=owner, workspace=workspace, title="Design", content="Initial"
        )
        start = Barrier(2)

        def save_revision(content):
            try:
                start.wait(timeout=10)
                update_document(
                    actor=owner, document_id=document.pk, title="Design", content=content
                )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(save_revision, "Revision A")
            second = executor.submit(save_revision, "Revision B")
            first.result(timeout=20)
            second.result(timeout=20)

        versions = list(document.versions.order_by("version_number"))
        self.assertEqual([version.version_number for version in versions], [1, 2, 3])
        self.assertEqual(versions[0].content, "Initial")
        self.assertCountEqual([version.content for version in versions[1:]], ["Revision A", "Revision B"])
        document.refresh_from_db()
        self.assertEqual(document.content, versions[-1].content)


class DocumentAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = make_user("owner", "1000")
        cls.editor = make_user("editor", "1001")
        cls.viewer = make_user("viewer", "1002")
        cls.outsider = make_user("outsider", "1003")
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")
        cls.other_workspace = create_workspace(owner=cls.outsider, name="Marketing")
        for user, role in (
            (cls.editor, WorkspaceMember.Role.EDITOR),
            (cls.viewer, WorkspaceMember.Role.VIEWER),
        ):
            WorkspaceMember.objects.create(workspace=cls.workspace, user=user, role=role)

        cls.document = create_document(
            actor=cls.owner, workspace=cls.workspace, title="Design", content="Initial"
        )

    def test_editor_can_create_and_update_with_actor_from_request(self):
        self.client.force_authenticate(self.editor)
        created = self.client.post(
            reverse("document-list"),
            {"title": "New design", "content": "  Draft\n", "workspace": self.workspace.pk,
             "created_by": self.owner.pk},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        document = Document.objects.get(pk=created.data["id"])
        self.assertEqual(document.created_by, self.editor)
        self.assertEqual(document.versions.get().content, "  Draft\n")

        updated = self.client.put(
            reverse("document-detail", args=[document.pk]),
            {"title": "New design", "content": "Revision", "workspace": self.other_workspace.pk},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.data)
        document.refresh_from_db()
        self.assertEqual(document.workspace, self.workspace)
        self.assertEqual(document.versions.get(version_number=2).saved_by, self.editor)

    def test_viewer_can_read_ordered_versions_but_cannot_write(self):
        update_document(actor=self.owner, document_id=self.document.pk, title="Design", content="New")
        self.client.force_authenticate(self.viewer)
        versions = self.client.get(reverse("document-versions", args=[self.document.pk]))
        self.assertEqual(versions.status_code, 200, versions.data)
        self.assertEqual([item["version_number"] for item in versions.data], [1, 2])

        payload = {"title": "Design", "content": "Denied", "workspace": self.workspace.pk}
        self.assertEqual(self.client.post(reverse("document-list"), payload, format="json").status_code, 403)
        self.assertEqual(
            self.client.put(reverse("document-detail", args=[self.document.pk]), payload, format="json").status_code,
            403,
        )

    def test_outsider_cannot_access_document_or_create_in_workspace(self):
        self.client.force_authenticate(self.outsider)
        payload = {"title": "Design", "content": "Denied", "workspace": self.workspace.pk}
        list_url = reverse("document-list")
        out_of_scope = self.client.post(list_url, payload, format="json")
        missing = self.client.post(list_url, {**payload, "workspace": uuid4()}, format="json")
        self.assertEqual(out_of_scope.status_code, 404)
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(out_of_scope.json(), missing.json())
        malformed = self.client.post(list_url, {**payload, "workspace": "invalid"}, format="json")
        self.assertEqual(malformed.status_code, 400)
        self.assertIn("workspace", malformed.data)
        self.assertEqual(
            self.client.put(reverse("document-detail", args=[self.document.pk]), payload, format="json").status_code,
            404,
        )
        self.assertEqual(self.client.get(reverse("document-versions", args=[self.document.pk])).status_code, 404)

    def test_inactive_workspace_blocks_owner_writes(self):
        self.workspace.is_active = False
        self.workspace.save(update_fields=["is_active"])
        self.client.force_authenticate(self.owner)
        payload = {"title": "Design", "content": "Denied", "workspace": self.workspace.pk}
        self.assertEqual(self.client.post(reverse("document-list"), payload, format="json").status_code, 403)
        self.assertEqual(
            self.client.put(reverse("document-detail", args=[self.document.pk]), payload, format="json").status_code,
            403,
        )
