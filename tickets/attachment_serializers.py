
import uuid
from pathlib import Path

from rest_framework import serializers

from accounts.models import User
from .models import TicketAttachment
from .storage import private_storage


ALLOWED_TYPES = {
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".webp": ("image/webp", b"RIFF"),
    ".pdf": ("application/pdf", b"%PDF-"),
}

MAX_FILE_SIZE = 5 * 1024 * 1024


class TicketAttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    visibility = serializers.ChoiceField(
        choices=TicketAttachment.Visibility.choices,
        default=TicketAttachment.Visibility.PUBLIC,
    )

    def validate_file(self, uploaded_file):
        extension = Path(uploaded_file.name).suffix.lower()

        if extension not in ALLOWED_TYPES:
            raise serializers.ValidationError(
                "Only JPG, JPEG, PNG, WEBP and PDF files are allowed."
            )

        if uploaded_file.size > MAX_FILE_SIZE:
            raise serializers.ValidationError(
                "File size must not exceed 5 MB."
            )

        signature = ALLOWED_TYPES[extension][1]
        header = uploaded_file.read(12)
        uploaded_file.seek(0)

        if not header.startswith(signature):
            raise serializers.ValidationError(
                "The file content does not match its extension."
            )

        if extension == ".webp" and header[8:12] != b"WEBP":
            raise serializers.ValidationError("Invalid WEBP file.")

        return uploaded_file

    def validate(self, attrs):
        request = self.context["request"]
        visibility = attrs["visibility"]
        user = request.user

        if (
            visibility == TicketAttachment.Visibility.INTERNAL
            and user.user_type in [
                User.UserType.STUDENT,
                User.UserType.FACULTY,
            ]
        ):
            raise serializers.ValidationError({
                "visibility": "Students and faculty cannot upload internal attachments."
            })

        return attrs

    def create(self, validated_data):
        ticket = self.context["ticket"]
        user = self.context["request"].user
        uploaded_file = validated_data["file"]

        extension = Path(uploaded_file.name).suffix.lower()
        file_type = ALLOWED_TYPES[extension][0]

        storage_name = (
            f"tickets/{ticket.id}/{uuid.uuid4().hex}{extension}"
        )

        storage_key = private_storage.save(
            storage_name,
            uploaded_file,
        )

        try:
            return TicketAttachment.objects.create(
                ticket=ticket,
                uploaded_by=user,
                storage_key=storage_key,
                file_type=file_type,
                file_size=uploaded_file.size,
                visibility=validated_data["visibility"],
            )
        except Exception:
            private_storage.delete(storage_key)
            raise


class TicketAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(
        source="uploaded_by.full_name",
        read_only=True,
    )

    class Meta:
        model = TicketAttachment
        fields = [
            "id",
            "uploaded_by_name",
            "file_type",
            "file_size",
            "visibility",
            "created_at",
        ]
        read_only_fields = fields
