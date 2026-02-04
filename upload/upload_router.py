# upload_router.py
from fastapi import APIRouter, UploadFile, File, Form
from .gcs_upload import upload_to_tenant

router = APIRouter()

@router.post("/")
async def upload_file(tenant_id: str = Form(...), file: UploadFile = File(...)):
    url = upload_to_tenant(tenant_id, file)
    return {"status": "uploaded", "url": url}
