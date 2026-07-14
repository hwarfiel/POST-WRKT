"""Object-storage abstraction for photos.

Photos never live in Postgres or on the app server's disk. In production the
``s3`` backend issues pre-signed PUT URLs so the client uploads bytes directly to
R2/S3, and the DB stores only the object key. The ``local`` backend writes to a
directory under ``MEDIA_ROOT`` and is for development only.

Every backend also exposes :meth:`strip_exif` — a hook the upload pipeline calls
so GPS/EXIF metadata is removed before an image is retained. The local stub is a
no-op placeholder; the real pipeline would re-encode via Pillow.
"""

from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod

from app.config import get_settings

_settings = get_settings()


class StorageBackend(ABC):
    @abstractmethod
    def presign_put(self, key: str, content_type: str) -> str:
        """Return a URL the client can PUT raw bytes to."""

    @abstractmethod
    def public_url(self, key: str) -> str:
        """Return the CDN/public URL for an already-stored object."""

    def new_key(self, user_id: int, kind: str, ext: str = "jpg") -> str:
        """Generate a unique object key namespaced by user and size class."""
        return f"users/{user_id}/{kind}/{uuid.uuid4().hex}.{ext}"

    def strip_exif(self, key: str) -> None:  # pragma: no cover - stub hook
        """Remove EXIF/GPS metadata from a stored image (prod re-encodes)."""
        return None


class LocalStorage(StorageBackend):
    """Dev backend: keys map to files under ``MEDIA_ROOT``."""

    def __init__(self) -> None:
        os.makedirs(_settings.media_root, exist_ok=True)

    def presign_put(self, key: str, content_type: str) -> str:
        # No signing locally; the client would PUT to this dev endpoint.
        return f"/dev-upload/{key}"

    def public_url(self, key: str) -> str:
        base = _settings.cdn_base_url or "/media"
        return f"{base}/{key}"


class S3Storage(StorageBackend):  # pragma: no cover - requires AWS/R2 creds
    """Production backend for AWS S3 / Cloudflare R2 (S3-compatible).

    Intentionally not wired to boto3 here so the project installs and tests with
    no cloud dependency; ``presign_put`` would call ``generate_presigned_url``.
    """

    def presign_put(self, key: str, content_type: str) -> str:
        raise NotImplementedError("Configure boto3/R2 credentials to enable S3 storage.")

    def public_url(self, key: str) -> str:
        base = _settings.cdn_base_url.rstrip("/")
        return f"{base}/{key}"


def get_storage() -> StorageBackend:
    """Return the configured storage backend."""
    if _settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage()
