from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from comments.models import Comment
from workspaces.models import WorkspaceMember
from workspaces.services import create_workspace

from ..models import Document, DocumentVersion

User = get_user_model()


class DocumentStatsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(email="owner@example.com", phone="1000")
        cls.editor = User.objects.create_user(email="editor@example.com", phone="1001")
        cls.viewer = User.objects.create_user(email="viewer@example.com", phone="1002")
        cls.outsider = User.objects.create_user(email="outsider@example.com", phone="1003")
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.editor, role=WorkspaceMember.Role.EDITOR
        )
        WorkspaceMember.objects.create(
            workspace=cls.workspace, user=cls.viewer, role=WorkspaceMember.Role.VIEWER
        )
        cls.document = Document.objects.create(
            workspace=cls.workspace, title="Design", content="Draft", created_by=cls.owner
        )
        cls.url = reverse("document-stats", args=[cls.document.pk])

    def test_stats_count_replies_and_distinct_non_null_version_savers(self):
        DocumentVersion.objects.bulk_create(
            [
                DocumentVersion(
                    document=self.document, version_number=number, content="Snapshot", saved_by=saver
                )
                for number, saver in enumerate((self.owner, self.editor, None), start=2)
            ]
        )
        comment = Comment.objects.create(
            document=self.document, author=self.viewer, content="Please clarify"
        )
        Comment.objects.create(
            document=self.document, author=None, parent=comment, content="Reply"
        )
        other_document = Document.objects.create(workspace=self.workspace, title="Other")
        Comment.objects.create(document=other_document, author=self.owner, content="Unrelated")

        self.client.force_authenticate(self.viewer)
        with self.assertNumQueries(2):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"version_count": 4, "comment_count": 2, "contributor_count": 2}
        )

    def test_new_document_counts_its_initial_snapshot(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"version_count": 1, "comment_count": 0, "contributor_count": 1}
        )

    def test_stats_do_not_expose_other_workspaces(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)
