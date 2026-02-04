from google.cloud import storage
import os

# ---------------- CONFIG ---------------- #
BUCKET_NAME = "rag-tenants-galaxiq"   # your bucket
TENANT_ROOT = "tenants"               # folder structure in GCS

# Path to your GCP key
# Make sure creds/gcp_service_key.json exists
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "creds/gcp_service_key.json"

# ---------------------------------------- #


def upload_to_tenant(tenant_id: str, file):
    """
    Uploads a file to Google Cloud Storage under:
    gs://<bucket>/tenants/<tenant_id>/raw/<filename>

    Args:
        tenant_id (str): Example "tenant_001"
        file (UploadFile): FastAPI UploadFile

    Returns:
        str: GCS full path of uploaded file
    """

    client = storage.Client()
    bucket = client.bucket(BUCKET_NAME)

    # Final storage path inside GCS
    blob_path = f"{TENANT_ROOT}/{tenant_id}/raw/{file.filename}"
    blob = bucket.blob(blob_path)

    # Upload file stream
    blob.upload_from_file(
        file.file,
        content_type=file.content_type
    )

    # Return full GCS path
    return f"gs://{BUCKET_NAME}/{blob_path}"
