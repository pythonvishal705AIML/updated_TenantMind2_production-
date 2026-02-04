###############################################################
#  PRODUCTION-GRADE SaaS RAG PREPROCESSOR 
#  Supports:
#   - content_hash
#   - metadata (JSONB)
#   - page_num
#   - pgvector: vector(1536)
###############################################################

import os
import re
import json
import math
import csv
import hashlib
import tempfile
from pathlib import Path
from dotenv import load_dotenv

from pypdf import PdfReader
import docx
from google.cloud import storage
import psycopg2
from openai import OpenAI

load_dotenv()

# --------------- CONFIG ----------------
BUCKET_NAME = os.getenv("GCS_BUCKET", "rag-tenants-galaxiq")
TENANT_ROOT = "tenants"

EMBED_MODEL = "text-embedding-3-small"  # 1536 dims

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT", 5432))
PG_DB = os.getenv("PG_DATABASE")
PG_USER = os.getenv("PG_USER")
PG_PASSWORD = os.getenv("PG_PASSWORD")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# POSTGRES CONNECTION

def connect_pg():
    return psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        database=PG_DB,
        user=PG_USER,
        password=PG_PASSWORD,
        sslmode="require"
    )


#TEXT CLEANING & NORMALIZATION

BAD_CHARS = ["\x00", "\u200b", "\ufeff", "\u2028", "\u2029", "\r", "\t"]

def clean_text(txt: str) -> str:
    for ch in BAD_CHARS:
        txt = txt.replace(ch, " ")
    txt = txt.replace("­", "")  # remove soft hyphens
    txt = re.sub(r"\s+", " ", txt)
    return txt.strip()


# PDF SMART READER 

def read_pdf(path: Path):
    """Return list of pages with cleaned text."""
    texts = []
    try:
        reader = PdfReader(str(path))

        for i, page in enumerate(reader.pages):
            txt = page.extract_text() or ""
            txt = clean_text(txt)
            if len(txt.strip()) < 5:
                continue
            texts.append((i + 1, txt)) 

    except Exception as e:
        print(f"⚠ PDF ERROR {path}: {e}")

    return texts


#OTHER FILE READERS

def read_docx_file(path: Path):
    try:
        doc = docx.Document(path)
        txt = "\n".join(p.text for p in doc.paragraphs)
        return [(1, clean_text(txt))]
    except:
        return []

def read_txt(path: Path):
    try:
        return [(1, clean_text(Path(path).read_text(errors="ignore")))]
    except:
        return []

def read_csv_file(path: Path):
    out = ""
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                out += ", ".join(row) + "\n"
    except:
        pass
    return [(1, clean_text(out))]

def read_json_structured(path: Path):
    blocks = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except:
        return [(1, read_txt(path))]

    if isinstance(data, list):
        for i, item in enumerate(data):
            blocks.append((i + 1, clean_text(json.dumps(item, ensure_ascii=False))))
    else:
        blocks.append((1, clean_text(json.dumps(data))))
    return blocks


# GUARANTEED-SAFE CHUNKER

def chunk_text(text: str):
    paragraphs = re.split(r"\n\s*\n", text)
    chunks = []

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        sentences = re.split(r'(?<=[.!?])\s+', para)

        buf = []
        buf_len = 0

        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue

            words = sent.split()
            if len(words) > 150:
                # hard split
                for i in range(0, len(words), 80):
                    chunks.append(" ".join(words[i:i+80]))
                continue

            if buf_len + len(words) > 250:
                chunks.append(" ".join(buf))
                buf = [sent]
                buf_len = len(words)
            else:
                buf.append(sent)
                buf_len += len(words)

        if buf:
            chunks.append(" ".join(buf))

    # secondary trim
    final = []
    for c in chunks:
        if len(c) <= 1500:
            final.append(c)
        else:
            for i in range(0, len(c), 1500):
                final.append(c[i:i+1500])
    return final


#EMBEDDING NORMALIZATION


def normalize_vector(vec):
    norm = math.sqrt(sum(x * x for x in vec))
    return [float(x / norm) for x in vec] if norm else vec

def embed(text: str):
    text = clean_text(text)
    res = client.embeddings.create(
        model=EMBED_MODEL,
        input=text[:12000]
    )
    return res.data[0].embedding


#LOAD FILES FROM GCS

def load_tenant_files(tenant_id):
    storage_client = storage.Client()
    prefix = f"{TENANT_ROOT}/{tenant_id}/raw/"
    print(f"\n📂 Loading: {prefix}")

    files = []
    for blob in storage_client.list_blobs(BUCKET_NAME, prefix=prefix):
        if blob.name.endswith("/"):
            continue

        filename = Path(blob.name).name
        ext = filename.lower().split(".")[-1]

        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            blob.download_to_filename(tmp.name)
            path = Path(tmp.name)

        if ext == "pdf":
            files.append((filename, read_pdf(path)))
        elif ext == "docx":
            files.append((filename, read_docx_file(path)))
        elif ext in ["txt", "md"]:
            files.append((filename, read_txt(path)))
        elif ext == "csv":
            files.append((filename, read_csv_file(path)))
        elif ext == "json":
            files.append((filename, read_json_structured(path)))
        else:
            files.append((filename, read_txt(path)))

    return files

#LOAD SCRAPED WEBSITE FILES FROM GCS

def load_scraped_files(tenant_id):
    storage_client = storage.Client()
    prefix = f"{TENANT_ROOT}/{tenant_id}/scraped_data/"
    print(f"\n🌐 Loading scraped pages: {prefix}")

    pages = []

    for blob in storage_client.list_blobs(BUCKET_NAME, prefix=prefix):
        if not blob.name.endswith(".txt"):
            continue

        filename = Path(blob.name).name

        # Download into temp file
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            blob.download_to_filename(tmp.name)
            path = Path(tmp.name)

        # Each scraped page = 1 text file
        txt = path.read_text(errors="ignore")
        txt = clean_text(txt)

        # Treat each scraped file as (page_num = 1, text)
        pages.append((filename, [(1, txt)]))

    return pages


#PROCESS TENANT

def hash_text(text: str):
    return hashlib.md5(text.encode("utf-8")).hexdigest()
def process_tenant(tenant_id):
    print(f"\n==============================")
    print(f"🟦 PROCESSING TENANT: {tenant_id}")
    print(f"==============================")

    # Load raw uploaded docs
    files = load_tenant_files(tenant_id)

    # Load scraped website text
    scraped_files = load_scraped_files(tenant_id)

    # Merge both
    files = files + scraped_files

    chunks = []

    for filename, pages in files:
        for page_num, text in pages:
            for chunk in chunk_text(text):
                h = hash_text(chunk)
                chunks.append({
                    "tenant_id": tenant_id,
                    "filename": filename,
                    "page_num": page_num,
                    "chunk": chunk,
                    "content_hash": h,
                    "metadata": json.dumps({
                        "tenant": tenant_id,
                        "filename": filename,
                        "page": page_num
                    })
                })

    print(f"📌 Total chunks: {len(chunks)}")

    conn = connect_pg()
    cur = conn.cursor()

    for i, c in enumerate(chunks, 1):
        try:
            emb = normalize_vector(embed(c["chunk"]))

            cur.execute(
                """
                INSERT INTO documents
                (tenant_id, filename, page_num, chunk, content_hash, metadata, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (tenant_id, content_hash)
                DO UPDATE SET
                    chunk = EXCLUDED.chunk,
                    metadata = documents.metadata || EXCLUDED.metadata,
                    embedding = EXCLUDED.embedding;
                """,
                (
                    c["tenant_id"],
                    c["filename"],
                    c["page_num"],
                    c["chunk"],
                    c["content_hash"],
                    c["metadata"],
                    emb,
                )
            )

            if i % 10 == 0:
                conn.commit()
                print(f"✔ {i}/{len(chunks)} embedded")

        except Exception as e:
            print(f"❌ Error embedding {c['filename']} page {c['page_num']}: {e}")

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Completed tenant: {tenant_id}")


#RUN ALL TENANTS

def list_tenants():
    storage_client = storage.Client()
    tenants = set()

    for blob in storage_client.list_blobs(BUCKET_NAME, prefix=f"{TENANT_ROOT}/"):
        parts = blob.name.split("/")
        if len(parts) > 2:
            tenants.add(parts[1])
    return sorted(tenants)

if __name__ == "__main__":
    tenants = list_tenants()
    print("🔍 Tenants detected:", tenants)

    for t in tenants:
        process_tenant(t)

    print("\n🎉 ALL TENANTS INGESTED SUCCESSFULLY!")
