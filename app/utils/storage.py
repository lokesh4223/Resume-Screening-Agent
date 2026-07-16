"""File storage backends: local and Supabase."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import BinaryIO, Optional
from uuid import uuid4

import aiofiles

from app.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageService:
    """Abstract storage operations for resume files."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.backend = self.settings.storage_backend.lower()
        if self.backend == "local":
            self.root = Path(self.settings.local_storage_path)
            (self.root / "resumes").mkdir(parents=True, exist_ok=True)
            (self.root / "exports").mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _local_path(self, stored_filename: str, folder: str = "resumes") -> Path:
        return self.root / folder / stored_filename

    async def save_resume(self, data: bytes, original_filename: str) -> tuple[str, str]:
        """Save resume bytes; returns (stored_filename, storage_path)."""
        ext = Path(original_filename).suffix.lower()
        stored_filename = f"{uuid4().hex}{ext}"

        if self.backend == "supabase":
            path = await self._save_supabase(data, stored_filename)
            return stored_filename, path

        path = self._local_path(stored_filename)
        async with aiofiles.open(path, "wb") as f:
            await f.write(data)
        return stored_filename, str(path)

    async def read_resume(self, storage_path: str, stored_filename: str) -> bytes:
        if self.backend == "supabase":
            return await self._read_supabase(stored_filename)

        path = Path(storage_path)
        if not path.exists():
            path = self._local_path(stored_filename)
        if not path.exists():
            raise AppException("File not found in storage", status_code=404, code="file_not_found")
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def delete_resume(self, storage_path: str, stored_filename: str) -> None:
        if self.backend == "supabase":
            await self._delete_supabase(stored_filename)
            return
        path = Path(storage_path)
        if path.exists():
            path.unlink()

    async def save_export(self, data: bytes, filename: str) -> str:
        if self.backend == "local":
            path = self.root / "exports" / filename
            async with aiofiles.open(path, "wb") as f:
                await f.write(data)
            return str(path)
        # For supabase, store under exports/ prefix
        await self._save_supabase(data, f"exports/{filename}", bucket_path=True)
        return f"exports/{filename}"

    async def _save_supabase(
        self, data: bytes, stored_filename: str, bucket_path: bool = False
    ) -> str:
        import httpx

        if not self.settings.supabase_url or not self.settings.supabase_key:
            raise AppException("Supabase storage is not configured", code="storage_config_error")

        object_path = stored_filename
        url = (
            f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/"
            f"{self.settings.supabase_bucket}/{object_path}"
        )
        headers = {
            "Authorization": f"Bearer {self.settings.supabase_key}",
            "apikey": self.settings.supabase_key,
            "Content-Type": "application/octet-stream",
        }
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, content=data, headers=headers)
            if response.status_code not in (200, 201):
                logger.error("supabase_upload_failed", status=response.status_code, body=response.text)
                raise AppException("Failed to upload file to Supabase", code="storage_error")
        return object_path

    async def _read_supabase(self, stored_filename: str) -> bytes:
        import httpx

        url = (
            f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/"
            f"{self.settings.supabase_bucket}/{stored_filename}"
        )
        headers = {
            "Authorization": f"Bearer {self.settings.supabase_key}",
            "apikey": self.settings.supabase_key,
        }
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(url, headers=headers)
            if response.status_code != 200:
                raise AppException("Failed to download file from Supabase", code="storage_error")
            return response.content

    async def _delete_supabase(self, stored_filename: str) -> None:
        import httpx

        url = (
            f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/"
            f"{self.settings.supabase_bucket}/{stored_filename}"
        )
        headers = {
            "Authorization": f"Bearer {self.settings.supabase_key}",
            "apikey": self.settings.supabase_key,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            await client.delete(url, headers=headers)


_storage: Optional[StorageService] = None


def get_storage_service() -> StorageService:
    global _storage
    if _storage is None:
        _storage = StorageService()
    return _storage
