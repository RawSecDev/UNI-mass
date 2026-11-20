"""Ensure the evidence bucket exists when S3 storage is configured.
No-op on filesystem storage. Replaces the minio/mc init container."""
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the S3 evidence bucket if it doesn't exist (no-op locally)."

    def handle(self, *args, **opts):
        endpoint = getattr(settings, "AWS_S3_ENDPOINT_URL", "")
        bucket = getattr(settings, "AWS_STORAGE_BUCKET_NAME", "")
        if not endpoint or not bucket:
            self.stdout.write("Filesystem storage — nothing to provision.")
            return
        import boto3
        from botocore.exceptions import ClientError

        s3 = boto3.client(
            "s3", endpoint_url=endpoint,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )
        try:
            s3.head_bucket(Bucket=bucket)
            self.stdout.write(f"Bucket '{bucket}' already exists.")
        except ClientError:
            s3.create_bucket(Bucket=bucket)
            self.stdout.write(self.style.SUCCESS(f"Bucket '{bucket}' created."))
        # private by default: block public access
        try:
            s3.put_public_access_block(
                Bucket=bucket,
                PublicAccessBlockConfiguration={
                    k: True for k in (
                        "BlockPublicAcls", "IgnorePublicAcls",
                        "BlockPublicPolicy", "RestrictPublicBuckets")},
            )
        except ClientError:
            pass  # MinIO older builds may not support it; bucket is private anyway
