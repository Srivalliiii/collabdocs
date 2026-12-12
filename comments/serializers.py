from rest_framework import serializers

from workspaces.membership_serializers import MemberUserSerializer

from .models import Comment


class CommentSerializer(serializers.ModelSerializer):
    document = serializers.PrimaryKeyRelatedField(read_only=True, pk_field=serializers.UUIDField())
    author = MemberUserSerializer(read_only=True)
    parent = serializers.PrimaryKeyRelatedField(read_only=True, pk_field=serializers.UUIDField())
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "document", "author", "content", "parent", "created_at", "replies")
        read_only_fields = fields

    def get_replies(self, comment) -> list[dict]:
        # The list action assembles threads from the same query as the root comments.
        return []


class CommentListParamsSerializer(serializers.Serializer):
    document = serializers.UUIDField()


class CommentCreateSerializer(CommentListParamsSerializer):
    content = serializers.CharField(trim_whitespace=False)
    parent = serializers.UUIDField(required=False, allow_null=True)

    def validate_content(self, content):
        if not content.strip():
            raise serializers.ValidationError("Comment content cannot be blank.")
        return content

    def create(self, validated_data):
        parent_id = validated_data.pop("parent", None)
        parent = None
        if parent_id is not None:
            parent = Comment.objects.filter(
                pk=parent_id, document=validated_data["document"]
            ).first()
            if parent is None:
                raise serializers.ValidationError(
                    {"parent": "The parent comment must belong to this document."}
                )
        return Comment.objects.create(parent=parent, **validated_data)

    def to_representation(self, instance):
        return CommentSerializer(instance, context=self.context).data
