
from rest_framework import serializers

from masterdata.models import Category, Location


class DuplicateCheckSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=5, max_length=200)
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.filter(is_active=True)
    )
    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.filter(is_active=True)
    )

    def validate(self, attrs):
        if not attrs["category"].default_department.is_active:
            raise serializers.ValidationError({
                "category": "The category's department is inactive."
            })

        return attrs
