import asyncio
import hashlib
import logging
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from core.config import get_settings

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "text/csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "image/png",
    "image/jpeg",
    "image/webp",
    "application/octet-stream",
}


class ObjectStorage:
    """File storage with a local development adapter and S3-compatible production adapter."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.driver = self.settings.object_storage_driver.strip().lower()
        self.root = self.settings.storage_root
        if self.driver not in {"local", "s3"}:
            raise ValueError("OBJECT_STORAGE_DRIVER must be either 'local' or 's3'")
        if self.driver == "local":
            self.root.mkdir(parents=True, exist_ok=True)

    def _s3_client(self):
        missing = [
            name for name, value in (
                ("S3_ENDPOINT_URL", self.settings.s3_endpoint_url),
                ("S3_ACCESS_KEY_ID", self.settings.s3_access_key_id),
                ("S3_SECRET_ACCESS_KEY", self.settings.s3_secret_access_key),
                ("S3_BUCKET", self.settings.s3_bucket),
            ) if not value
        ]
        if missing:
            raise RuntimeError(f"S3 object storage is missing required configuration: {', '.join(missing)}")
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("Install boto3 to use S3-compatible object storage") from exc
        return boto3.client(
            "s3",
            endpoint_url=self.settings.s3_endpoint_url,
            aws_access_key_id=self.settings.s3_access_key_id,
            aws_secret_access_key=self.settings.s3_secret_access_key,
            region_name=self.settings.s3_region,
        )

    async def save_upload(self, upload: UploadFile, tenant_id: str) -> tuple[str, dict[str, str | int]]:
        filename = Path(upload.filename or "upload.bin").name
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"Unsupported file type: {suffix or 'unknown'}")
        if upload.content_type and upload.content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported content type")

        digest = hashlib.sha256()
        content = bytearray()
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            content.extend(chunk)
            if len(content) > self.settings.max_upload_bytes:
                raise HTTPException(status_code=413, detail="File exceeds the configured upload limit")
            digest.update(chunk)

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        if suffix == ".pdf" and not bytes(content[:8]).startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail="The file does not have a valid PDF signature")

        safe_tenant = re.sub(r"[^a-zA-Z0-9_-]", "_", tenant_id)
        object_name = f"{uuid4().hex}{suffix}"
        if self.driver == "s3":
            key = f"{safe_tenant}/{object_name}"
            client = self._s3_client()
            await asyncio.to_thread(
                client.put_object,
                Bucket=self.settings.s3_bucket,
                Key=key,
                Body=bytes(content),
                ContentType=upload.content_type or "application/octet-stream",
            )
            location = f"s3://{self.settings.s3_bucket}/{key}"
        else:
            tenant_dir = self.root / safe_tenant
            tenant_dir.mkdir(parents=True, exist_ok=True)
            destination = tenant_dir / object_name
            destination.write_bytes(content)
            location = str(destination)

        return location, {
            "filename": filename,
            "mime_type": upload.content_type or "application/octet-stream",
            "size_bytes": len(content),
            "checksum": digest.hexdigest(),
        }

    @contextmanager
    def local_path(self, location: str) -> Iterator[str]:
        """Yield a local path for parsers; S3 objects are downloaded to a temporary file."""
        if not location.startswith("s3://"):
            yield location
            return

        parsed = urlparse(location)
        bucket = parsed.netloc
        key = parsed.path.lstrip("/")
        if not bucket or not key:
            raise ValueError("Invalid S3 object reference")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=Path(key).suffix, delete=False) as temp_file:
                temp_path = temp_file.name
            with open(temp_path, "wb") as destination:
                self._s3_client().download_fileobj(bucket, key, destination)
            yield temp_path
        finally:
            if temp_path:
                Path(temp_path).unlink(missing_ok=True)

    def delete(self, location: str) -> None:
        if not location:
            return
        if location.startswith("s3://"):
            parsed = urlparse(location)
            if not parsed.netloc or not parsed.path.lstrip("/"):
                raise ValueError("Invalid S3 object reference")
            self._s3_client().delete_object(Bucket=parsed.netloc, Key=parsed.path.lstrip("/"))
            return
        Path(location).unlink(missing_ok=True)


# Backward-compatible name for existing imports and tests.
LocalObjectStorage = ObjectStorage
