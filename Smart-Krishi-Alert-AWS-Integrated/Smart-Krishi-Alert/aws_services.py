"""Optional AWS integrations for Smart Krishi Alert.

Uses the standard boto3 credential chain (prefer an EC2 instance role). AWS is
optional: core Flask and SQLite features continue to work without AWS settings.
"""
import logging
import os
import uuid
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

def aws_region():
    return os.getenv("AWS_REGION", "ap-south-1").strip() or "ap-south-1"

def s3_is_configured():
    return bool(os.getenv("AWS_S3_BUCKET", "").strip())

def get_s3_client():
    import boto3
    return boto3.client("s3", region_name=aws_region())

def upload_crop_photo(file_storage, farmer_id, crop_id):
    filename = secure_filename(file_storage.filename or "")
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    content_type = (file_storage.mimetype or "").lower()
    if extension not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_MIME_TYPES:
        raise ValueError("Upload a JPG, PNG or WEBP image.")
    bucket = os.getenv("AWS_S3_BUCKET", "").strip()
    if not bucket:
        raise RuntimeError("AWS_S3_BUCKET is not configured.")
    key = f"farmers/{int(farmer_id)}/crops/{int(crop_id)}/{uuid.uuid4().hex}.{extension}"
    get_s3_client().upload_fileobj(
        file_storage, bucket, key,
        ExtraArgs={"ContentType": content_type, "ServerSideEncryption": "AES256"},
    )
    return key

def list_crop_photos(farmer_id, crop_id):
    bucket = os.getenv("AWS_S3_BUCKET", "").strip()
    if not bucket:
        return []
    client = get_s3_client()
    prefix = f"farmers/{int(farmer_id)}/crops/{int(crop_id)}/"
    response = client.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=30)
    photos = []
    for item in response.get("Contents", []):
        key = item["Key"]
        photos.append({
            "url": client.generate_presigned_url(
                "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=3600
            ),
            "name": key.rsplit("/", 1)[-1],
        })
    return photos

def configure_cloudwatch_logging(app):
    """Send application logs to CloudWatch when a log group is configured."""
    group = os.getenv("AWS_CLOUDWATCH_LOG_GROUP", "").strip()
    if not group:
        return
    try:
        import boto3
        import watchtower
        logs_client = boto3.client("logs", region_name=aws_region())
        handler = watchtower.CloudWatchLogHandler(
            boto3_client=logs_client,
            log_group_name=group,
            stream_name=os.getenv("AWS_CLOUDWATCH_LOG_STREAM", "smart-krishi-alert"),
            create_log_group=True,
        )
        handler.setLevel(logging.INFO)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info("CloudWatch logging enabled for Smart Krishi Alert")
    except Exception:
        # Never prevent the app from starting if the optional AWS log service is down.
        app.logger.exception("CloudWatch logging could not be initialized; local logging remains active")
