from uuid import uuid4

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from audit_logs.models import AuditLog
from documents.models import Document
from documents.services import create_document
from workspaces.models import WorkspaceMember
from workspaces.services import create_workspace

from .models import Tag


class DocumentTagAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.owner = user_model.objects.create_user(email="owner@example.com", phone="1000")
        cls.editor = user_model.objects.create_user(email="editor@example.com", phone="1001")
        cls.viewer = user_model.objects.create_user(email="viewer@example.com", phone="1002")
        cls.outsider = user_model.objects.create_user(email="outsider@example.com", phone="1003")
        cls.workspace = create_workspace(owner=cls.owner, name="Engineering")
        for user, role in (
            (cls.editor, WorkspaceMember.Role.EDITOR),
            (cls.viewer, WorkspaceMember.Role.VIEWER),
        ):
            WorkspaceMember.objects.create(workspace=cls.workspace, user=user, role=role)
        cls.other_workspace = create_workspace(owner=cls.outsider, name="Other workspace")
        cls.document = create_document(
            actor=cls.owner, workspace=cls.workspace, title="Design notes", content="Draft"
        )
        cls.attachment_url = reverse("document-tags", args=[cls.document.pk])

    def test_create_tag_requires_authentication_and_rejects_duplicates(self):
        url = reverse("tag-list")
        self.assertEqual(self.client.post(url, {"name": "python"}, format="json").status_code, 401)
        self.client.force_authenticate(self.editor)
        response = self.client.post(url, {"name": " python "}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name"], "python")
        self.assertEqual(self.client.post(url, {"name": "python"}, format="json").status_code, 400)
        self.assertEqual(Tag.objects.count(), 1)

    def test_attach_tags_is_atomic_and_does_not_create_an_extra_document_version(self):
        first = Tag.objects.create(name="python")
        second = Tag.objects.create(name="api")
        self.client.force_authenticate(self.editor)
        response = self.client.post(
            self.attachment_url, {"tag_ids": [first.pk, uuid4()]}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.document.tags.exists())

        tags = [str(first.pk), str(second.pk)]
        for _ in range(2):
            response = self.client.post(
                self.attachment_url, {"tag_ids": [*tags, tags[0]]}, format="json"
            )
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.json(), {"tag_ids": tags})
        self.assertEqual(self.document.tags.count(), 2)
        self.assertEqual(self.document.versions.count(), 1)
        self.assertEqual(AuditLog.objects.filter(object_id=str(self.document.pk)).count(), 1)

    def test_attachment_enforces_role_scope_and_workspace_state(self):
        tag = Tag.objects.create(name="python")
        data = {"tag_ids": [tag.pk]}
        for user, expected_status in ((self.viewer, 403), (self.outsider, 404)):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                self.assertEqual(
                    self.client.post(self.attachment_url, data, format="json").status_code,
                    expected_status,
                )
        self.workspace.is_active = False
        self.workspace.save(update_fields=["is_active"])
        self.client.force_authenticate(self.owner)
        self.assertEqual(
            self.client.post(self.attachment_url, data, format="json").status_code, 403
        )
        self.assertFalse(self.document.tags.exists())

    def test_document_list_combines_tag_and_title_filters_without_leaking_documents(self):
        python = Tag.objects.create(name="python")
        api = Tag.objects.create(name="api")
        self.document.tags.add(python, api)
        roadmap = create_document(
            actor=self.owner, workspace=self.workspace, title="Roadmap", content="Draft"
        )
        roadmap.tags.add(api)
        hidden = create_document(
            actor=self.outsider, workspace=self.other_workspace, title="Design", content="Draft"
        )
        hidden.tags.add(python)
        self.client.force_authenticate(self.viewer)
        url = reverse("document-list")

        response = self.client.get(url, {"tag": "python", "search": "design"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([doc["id"] for doc in response.json()], [str(self.document.pk)])

        response = self.client.get(url, {
            "workspace": self.workspace.pk,
            "status": Document.Status.DRAFT,
            "tag": ["python", "api"],
            "search": ["design", "roadmap"],
        })
        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            [doc["id"] for doc in response.json()], [str(self.document.pk), str(roadmap.pk)]
        )
