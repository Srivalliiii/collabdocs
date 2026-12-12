from rest_framework import serializers

from .models import Tag


class TagSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=100)

    class Meta:
        model = Tag
        fields = ("id", "name")
        read_only_fields = ("id",)

    def create(self, validated_data):
        tag, created = Tag.objects.get_or_create(**validated_data)
        if not created:
            raise serializers.ValidationError({"name": "A tag with this name already exists."})
        return tag


class DocumentTagSerializer(serializers.Serializer):
    tag_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)

    def validate_tag_ids(self, tag_ids):
        unique_ids = list(dict.fromkeys(tag_ids))
        existing_count = Tag.objects.filter(pk__in=unique_ids).count()
        if existing_count != len(unique_ids):
            raise serializers.ValidationError("One or more tags do not exist.")
        return unique_ids
