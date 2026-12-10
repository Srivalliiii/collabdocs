from django.test import SimpleTestCase

from .serializers import WorkspaceSerializer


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