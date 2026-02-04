# # scraper/storage.py
# import os
# from scraper.config import MODE, GCS_BUCKET, GCS_ROOT, GOOGLE_APPLICATION_CREDENTIALS

# if MODE == "GCS":
#     os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_APPLICATION_CREDENTIALS
#     from google.cloud import storage
#     _gcs_client = storage.Client()
#     _gcs_bucket = _gcs_client.bucket(GCS_BUCKET)

# def _local_ensure_dir(path):
#     os.makedirs(path, exist_ok=True)

# def save_text(tenant_id: str, filename: str, text: str):
#     path = f"{GCS_ROOT}/{tenant_id}/scraped_data/{filename}.txt"
#     if MODE == "GCS":
#         blob = _gcs_bucket.blob(path)
#         blob.upload_from_string(text, content_type="text/plain")
#         print("[GCS TEXT SAVED]", path)
#     else:
#         folder = os.path.join("scraped_data", tenant_id)
#         _local_ensure_dir(folder)
#         fp = os.path.join(folder, filename + ".txt")
#         with open(fp, "w", encoding="utf-8") as f:
#             f.write(text)
#         print("[LOCAL TEXT SAVED]", fp)

# def save_file(tenant_id: str, filename: str, data: bytes, ext: str):
#     path = f"{GCS_ROOT}/{tenant_id}/scraped_data/{filename}{ext}"
#     if MODE == "GCS":
#         blob = _gcs_bucket.blob(path)
#         blob.upload_from_string(data)
#         print("[GCS FILE SAVED]", path)
#     else:
#         folder = os.path.join("scraped_data", tenant_id)
#         _local_ensure_dir(folder)
#         fp = os.path.join(folder, filename + ext)
#         with open(fp, "wb") as f:
#             f.write(data)
#         print("[LOCAL FILE SAVED]", fp)



import os
from google.cloud import storage
from scraper.config import GCS_BUCKET, GCS_ROOT, GOOGLE_APPLICATION_CREDENTIALS

# Always GCS
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_APPLICATION_CREDENTIALS

_client = storage.Client()
_bucket = _client.bucket(GCS_BUCKET)

if not _bucket.exists():
    raise RuntimeError(f"GCS bucket not accessible: {GCS_BUCKET}")

def save_text(tenant_id: str, filename: str, text: str):
    path = f"{GCS_ROOT}/{tenant_id}/scraped_data/{filename}.txt"
    _bucket.blob(path).upload_from_string(
        text,
        content_type="text/plain"
    )
    print("[GCS TEXT SAVED]", path)

def save_file(tenant_id: str, filename: str, data: bytes, ext: str):
    path = f"{GCS_ROOT}/{tenant_id}/scraped_data/{filename}{ext}"
    _bucket.blob(path).upload_from_string(data)
    print("[GCS FILE SAVED]", path)
