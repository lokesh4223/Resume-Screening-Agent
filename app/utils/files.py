"""File validation helpers."""

from pathlib import Path

from fastapi import UploadFile

from app.config import get_settings
from app.core.exceptions import FileValidationError


async def validate_resume_upload(file: UploadFile) -> bytes:
    """Validate extension, content type, and size; return file bytes."""
    settings = get_settings()
    if not file.filename:
        raise FileValidationError("Filename is required")

    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extension_list:
        raise FileValidationError(
            f"Unsupported file type '{ext}'. Allowed: {settings.allowed_extension_list}"
        )

    data = await file.read()
    if not data:
        raise FileValidationError("Uploaded file is empty")
    if len(data) > settings.max_upload_bytes:
        raise FileValidationError(
            f"File exceeds maximum size of {settings.max_upload_size_mb} MB"
        )

    # Magic-byte checks
    if ext == "pdf" and not data.startswith(b"%PDF"):
        raise FileValidationError("File content is not a valid PDF")
    if ext == "docx" and not data[:2] == b"PK":
        raise FileValidationError("File content is not a valid DOCX")

    return data
