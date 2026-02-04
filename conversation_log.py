import json
from datetime import datetime
from google.cloud import storage

BUCKET_NAME = "rag-tenants-galaxiq"
TENANT_ROOT = "tenants"

def log_conversation(tenant_id, query, intent, tool, answer):
    client = storage.Client()
    bucket = client.bucket(BUCKET_NAME)

    # One file per day (BEST PRACTICE)
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    blob_path = f"{TENANT_ROOT}/{tenant_id}/conversations/{date_str}.jsonl"
    blob = bucket.blob(blob_path)

    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "tenant_id": tenant_id,
        "query": query,
        "intent": intent,
        "tool": tool,
        "answer": answer
    }

    line = json.dumps(record, ensure_ascii=False) + "\n"

    # Append-safe write
    if blob.exists():
        old = blob.download_as_text()
        blob.upload_from_string(old + line, content_type="application/json")
    else:
        blob.upload_from_string(line, content_type="application/json")
