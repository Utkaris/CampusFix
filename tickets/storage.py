
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage


PRIVATE_UPLOAD_ROOT = Path(settings.BASE_DIR) / "private_uploads"

private_storage = FileSystemStorage(
    location=PRIVATE_UPLOAD_ROOT,
    base_url=None,
)
