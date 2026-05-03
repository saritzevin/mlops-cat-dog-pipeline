import os
import boto3

S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "http://localhost:9000")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "minio")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "minio123")
S3_BUCKET = os.getenv("S3_BUCKET", "images")


client = boto3.client(
    "s3",
    endpoint_url=S3_ENDPOINT_URL,
    aws_access_key_id=S3_ACCESS_KEY,
    aws_secret_access_key=S3_SECRET_KEY,
)


def ensure_bucket():
    buckets = client.list_buckets()
    names = [b["Name"] for b in buckets["Buckets"]]

    if S3_BUCKET not in names:
        client.create_bucket(Bucket=S3_BUCKET)


def upload_bytes(data: bytes, key: str, metadata: dict | None = None):
    ensure_bucket()

    client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=data,
        Metadata=metadata or {}
    )


def download_bytes(key: str) -> bytes:
    obj = client.get_object(Bucket=S3_BUCKET, Key=key)
    return obj["Body"].read()