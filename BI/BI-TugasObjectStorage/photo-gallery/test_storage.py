
import os
import uuid
import filecmp
import tempfile
from pathlib import Path

import boto3
from dotenv import load_dotenv
from botocore.config import Config

load_dotenv()

endpoint = os.getenv("S3_ENDPOINT")
access_key = os.getenv("S3_ACCESS_KEY")
secret_key = os.getenv("S3_SECRET_KEY")
bucket = os.getenv("S3_BUCKET")
region = os.getenv("S3_REGION", "us-east-1")

if not all([endpoint, access_key, secret_key, bucket]):
    raise ValueError("Missing S3 configuration in .env")

s3 = boto3.client(
    "s3",
    endpoint_url=endpoint,
    aws_access_key_id=access_key,
    aws_secret_access_key=secret_key,
    region_name=region,
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"}
    )
)

print("Connected to S3 client.")

s3.head_bucket(Bucket=bucket)
print(f"Bucket accessible: {bucket}")

image_path = Path(
    input("Enter the full path to a JPG or PNG image: ").strip().strip('"')
)

if not image_path.is_file():
    raise FileNotFoundError(f"Image not found: {image_path}")

object_key = f"python-test/{uuid.uuid4().hex}-{image_path.name}"

s3.upload_file(
    str(image_path),
    bucket,
    object_key
)

print(f"Upload successful: {object_key}")

metadata = s3.head_object(
    Bucket=bucket,
    Key=object_key
)

print(f"Object size: {metadata['ContentLength']} bytes")

with tempfile.TemporaryDirectory() as temp_dir:
    downloaded = Path(temp_dir) / image_path.name

    s3.download_file(
        bucket,
        object_key,
        str(downloaded)
    )

    if not filecmp.cmp(image_path, downloaded, shallow=False):
        raise RuntimeError("Downloaded file does not match original!")

print("Download successful.")
print("File integrity verified!")
print("\nAll storage tests passed.")
