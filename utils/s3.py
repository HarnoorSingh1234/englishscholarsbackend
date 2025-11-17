"""High-level helpers for interacting with S3 using presigned URLs."""

import logging
from typing import Dict, Optional

import boto3
from botocore.client import Config
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

session_kwargs = {"region_name": settings.aws_region}
if settings.aws_access_key_id and settings.aws_secret_access_key:
    session_kwargs.update(
        {
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
        }
    )

_session = boto3.session.Session(**session_kwargs)
_s3_client = _session.client(
    "s3",
    config=Config(signature_version="s3v4"),
)


def generate_presigned_upload(
    key: str,
    content_type: str,
    expires_in: Optional[int] = None,
) -> Dict[str, str]:
    """Return a presigned POST for direct browser uploads."""

    expiration = expires_in or settings.presigned_url_expires_seconds
    logger.info("Generating upload URL for key=%s", key)
    return _s3_client.generate_presigned_post(
        Bucket=settings.s3_bucket_name,
        Key=key,
        Fields={"acl": "private", "Content-Type": content_type},
        Conditions=[
            {"acl": "private"},
            {"Content-Type": content_type},
        ],
        ExpiresIn=expiration,
    )


def generate_presigned_get(
    key: str,
    expires_in: Optional[int] = None,
) -> str:
    """Return a presigned GET URL for temporary direct download."""

    expiration = expires_in or settings.presigned_url_expires_seconds
    logger.info("Generating download URL for key=%s", key)
    return _s3_client.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": settings.s3_bucket_name, "Key": key},
        ExpiresIn=expiration,
    )


def generate_presigned_put(
    key: str,
    content_type: str | None = None,
    expires_in: Optional[int] = None,
    include_content_type: bool = True,
    include_acl: bool = False,
) -> Dict[str, object]:
    """Return a presigned PUT URL and headers for uploading a file directly.

    The returned dict contains:
      - url: the presigned URL to PUT to
      - headers: headers the client should send with the PUT (e.g. Content-Type)

    This is suitable for programmatic uploads (curl, server-to-server, PowerShell).
    """

    expiration = expires_in or settings.presigned_url_expires_seconds
    logger.info("Generating presigned PUT URL for key=%s", key)
    params = {"Bucket": settings.s3_bucket_name, "Key": key}
    if include_content_type and content_type:
        params["ContentType"] = content_type
    if include_acl:
        # Sign the request for private ACL so the client doesn't need to set x-amz-acl
        params["ACL"] = "private"

    url = _s3_client.generate_presigned_url(
        ClientMethod="put_object",
        Params=params,
        ExpiresIn=expiration,
    )
    headers = {}
    if include_content_type and content_type:
        headers["Content-Type"] = content_type
    return {"url": url, "headers": headers}


def delete_object(key: str) -> None:
    """Delete an object from S3."""

    logger.info("Deleting object at key=%s", key)
    _s3_client.delete_object(Bucket=settings.s3_bucket_name, Key=key)
