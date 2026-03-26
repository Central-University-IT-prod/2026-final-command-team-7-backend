from uuid import uuid4
from pathlib import Path
import json
from minio.error import S3Error
from fastapi import UploadFile

from src.core.settings import settings
from src.core.minio_client import minio_client


def ensure_bucket_exists() -> None:
    bucket = settings.minio_bucket
    if not minio_client.bucket_exists(bucket):
        minio_client.make_bucket(bucket)


def ensure_bucket_policy() -> None:
    bucket = settings.minio_bucket

    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"AWS": "*"},
                "Action": ["s3:GetObject"],
                "Resource": [f"arn:aws:s3:::{bucket}/*"],
            }
        ],
    }

    minio_client.set_bucket_policy(bucket, json.dumps(policy))


def ensure_bucket_and_policy() -> None:
    ensure_bucket_exists()
    ensure_bucket_policy()


def upload_file_to_minio(file: UploadFile, user_id: str) -> str:
    ensure_bucket_exists()

    ext = Path(file.filename).suffix if file.filename else ""
    object_name = f"users/{user_id}/{uuid4().hex}{ext}"

    file.file.seek(0)

    minio_client.put_object(
        bucket_name=settings.minio_bucket,
        object_name=object_name,
        data=file.file,
        length=-1,
        part_size=10 * 1024 * 1024,
        content_type=file.content_type,
    )

    return object_name


def delete_file_from_minio(object_name: str) -> None:
    ensure_bucket_exists()

    try:
        minio_client.stat_object(settings.minio_bucket, object_name)
    except S3Error as e:
        if e.code in ("NoSuchKey", "NoSuchObject", "NoSuchBucket"):
            return
        raise

    minio_client.remove_object(
        bucket_name=settings.minio_bucket,
        object_name=object_name,
    )

def build_file_url(object_name: str) -> str:
    base = settings.minio_public_url.rstrip("/")
    bucket = settings.minio_bucket
    return f"{base}/{bucket}/{object_name}"