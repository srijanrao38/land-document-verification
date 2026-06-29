from pathlib import Path

from django.core.exceptions import ValidationError


ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def validate_document_file(file_obj) -> None:
    """Validate size, extension, and magic bytes without trusting browser MIME data."""
    extension = Path(file_obj.name).suffix.casefold()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError("Only PDF, PNG, JPG, and JPEG files are accepted.")
    if file_obj.size == 0:
        raise ValidationError("The uploaded file is empty.")
    if file_obj.size > 20 * 1024 * 1024:
        raise ValidationError("File must be 20 MB or smaller.")
    position = file_obj.tell() if hasattr(file_obj, "tell") else 0
    header = file_obj.read(16)
    file_obj.seek(position)
    if not any(header.startswith(signature) for signature in SIGNATURES[extension]):
        raise ValidationError("The file contents do not match its extension.")

