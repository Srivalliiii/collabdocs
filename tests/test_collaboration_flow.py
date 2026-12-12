from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from audit_logs.models import AuditLog
from documents.services import create_document, update_document
from workspaces.models import WorkspaceMember
from workspaces.services import create_workspace

User = get_user_model()


class CollaborationEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="owner@example.com", phone="1000")
        cls.editor = User.objects.create_user(email="editor@example.com", phone="1001")
        cls.viewer = User.objects.create_user(email="viewer@example.com", phone="1002")
        cls.outsider = User.objects.create_user(email="outsider@example.com", phone="1003")
        cls.workspace = create_workspace(owner=cls.owner, name="Design workspace")
        cls.other_workspace = create_workspace(owner=cls.outsider, name="Other workspace")
        for user, role in (
            (cls.editor, WorkspaceMember.Role.EDITOR),
            (cls.viewer, WorkspaceMember.Role.VIEWER),
        ):
            WorkspaceMember.objects.create(workspace=cls.workspace, user=user, role=role)
        WorkspaceMember.objects.create(
            workspace=cls.other_workspace, user=cls.owner, role=WorkspaceMember.Role.EDITOR
        )
        cls.document = create_document(
            actor=cls.owner, workspace=cls.workspace, title="Design", content="Draft"
        )
        cls.other_document = create_document(
            actor=cls.outsider, workspace=cls.other_workspace, title="Other", content="Draft"
        )
        cls.comments_url = reverse("comment-list")

    def post_comment(self, document, content, **fields):
        return self.client.post(
            self.comments_url,
            {"document": str(document.pk), "content": content, **fields},
            format="json",
        )

    def test_comment_threads_and_aggregates(self):
        self.client.force_authenticate(self.editor)
        root = self.post_comment(self.document, "Please clarify", author=str(self.owner.pk))
        self.assertEqual(root.status_code, 201, root.data)
        self.assertEqual(root.data["author"]["id"], str(self.editor.pk))
        reply = self.post_comment(self.document, "Reply", parent=root.data["id"])
        self.assertEqual(reply.status_code, 201, reply.data)
        nested = self.post_comment(self.document, "Follow-up", parent=reply.data["id"])
        self.assertEqual(nested.status_code, 201, nested.data)
        other = self.post_comment(self.document, "Another root")
        self.assertEqual(other.status_code, 201, other.data)
        create_document(actor=self.editor, workspace=self.workspace, title="Second", content="Draft")
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.post_comment(self.other_document, "Outside the summary").status_code, 201)

        self.client.force_authenticate(self.viewer)
        with self.assertNumQueries(3):
            threads = self.client.get(self.comments_url, {"document": str(self.document.pk)})
        self.assertEqual(threads.status_code, 200)
        self.assertEqual([item["id"] for item in threads.data], [root.data["id"], other.data["id"]])
        self.assertEqual(
            threads.data[0]["replies"][0]["replies"][0]["id"], nested.data["id"]
        )
        summary = self.client.get(reverse("workspace-summary", args=[self.workspace.pk]))
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json(), {"document_count": 2, "member_count": 3, "total_comments": 4})
        stats = self.client.get(reverse("document-stats", args=[self.document.pk]))
        self.assertEqual(stats.json()["comment_count"], 4)

    def test_comment_access_and_parent_validation(self):
        self.client.force_authenticate(self.editor)
        root = self.post_comment(self.document, "Original")
        self.assertEqual(root.status_code, 201)
        self.assertEqual(self.post_comment(self.document, "  ").status_code, 400)
        self.assertEqual(
            self.post_comment(self.document, "Unknown parent", parent=str(uuid4())).status_code, 400
        )

        self.client.force_authenticate(self.owner)
        cross_document = self.post_comment(self.other_document, "Wrong parent", parent=root.data["id"])
        self.assertEqual(cross_document.status_code, 400)
        self.assertIn("parent", cross_document.data)
        self.assertEqual(self.client.get(self.comments_url).status_code, 400)

        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.post_comment(self.document, "Denied").status_code, 403)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.post_comment(self.document, "Hidden").status_code, 404)
        self.assertEqual(
            self.client.get(self.comments_url, {"document": str(self.document.pk)}).status_code, 404
        )
        self.assertEqual(
            self.client.get(reverse("workspace-summary", args=[self.workspace.pk])).status_code, 404
        )

    def test_audit_list_is_admin_scoped_and_filters_actor_and_inclusive_dates(self):
        update_document(actor=self.editor, document_id=self.document.pk, title="Design", content="New")
        updated = AuditLog.objects.get(object_id=str(self.document.pk), action=AuditLog.Action.UPDATED)
        old = timezone.now() - timedelta(days=1)
        AuditLog.objects.filter(object_id=str(self.document.pk), action=AuditLog.Action.CREATED).update(
            timestamp=old
        )
        AuditLog.objects.create(
            actor=self.owner, model_name="Workspace", object_id=str(self.document.pk),
            action=AuditLog.Action.CREATED,
        )
        url = reverse("audit-log-list")

        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_authenticate(self.owner)
        visible = self.client.get(url)
        self.assertEqual(visible.status_code, 200)
        self.assertEqual([log["action"] for log in visible.json()], ["updated", "created"])
        self.assertTrue(all(log["object_id"] == str(self.document.pk) for log in visible.json()))
        response = self.client.get(url, {
            "actor": str(self.owner.pk),
            "date_from": updated.timestamp.isoformat(),
            "date_to": updated.timestamp.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual([log["id"] for log in response.json()], [str(updated.pk)])
        self.assertEqual(self.client.get(url, {"actor": str(self.editor.pk)}).json(), [])
        response = self.client.get(url, {
            "date_from": updated.timestamp.isoformat(), "date_to": old.isoformat(),
        })
        self.assertEqual(response.status_code, 400)
