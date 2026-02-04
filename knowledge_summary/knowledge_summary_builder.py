import os
import json
import psycopg2
from datetime import datetime
from google.cloud import storage
from openai import OpenAI
from dotenv import load_dotenv
import re


load_dotenv()

BUCKET_NAME = os.getenv("GCS_BUCKET", "rag-tenants-galaxiq")
TENANT_ROOT = "tenants"

PG_HOST = os.getenv("PG_HOST")
PG_PORT = int(os.getenv("PG_PORT", 5432))
PG_DB = os.getenv("PG_DATABASE")
PG_USER = os.getenv("PG_USER")
PG_PASSWORD = os.getenv("PG_PASSWORD")

OPENAI_MODEL = "gpt-4o-mini"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def connect_pg():
    return psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        database=PG_DB,
        user=PG_USER,
        password=PG_PASSWORD,
        sslmode="require"
    )

def fetch_tenant_knowledge(tenant_id: str):
    conn = connect_pg()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT filename, chunk
        FROM documents
        WHERE tenant_id = %s
        ORDER BY filename;
        """,
        (tenant_id,)
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()

    docs = {}
    for fname, chunk in rows:
        docs.setdefault(fname, []).append(chunk)

    return docs


def upload_json(tenant_id, name, data):
    storage_client = storage.Client()
    bucket = storage_client.bucket(BUCKET_NAME)

    path = f"{TENANT_ROOT}/{tenant_id}/knowledge_summary/{name}.json"
    blob = bucket.blob(path)

    blob.upload_from_string(
        json.dumps(data, indent=2, ensure_ascii=False),
        content_type="application/json"
    )


def extract_json(text: str):
    """
    Extract first JSON object from text safely.
    """
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {"error": "No JSON returned", "raw": text[:500]}
    try:
        return json.loads(match.group())
    except Exception:
        return {"error": "Invalid JSON", "raw": text[:500]}

def analyze(prompt: str):
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You are a strict JSON generator. Return ONLY JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
    )

    text = response.choices[0].message.content.strip()
    return extract_json(text)


def generate_knowledge_summary(tenant_id: str):
    print(f"🧠 Building knowledge summary for tenant: {tenant_id}")

    docs = fetch_tenant_knowledge(tenant_id)
    if not docs:
        print("⚠ No knowledge found")
        return

    overview = {
        "documents": list(docs.keys()),
        "total_documents": len(docs),
        "generated_at": datetime.utcnow().isoformat() + "Z"
    }
    upload_json(tenant_id, "overview", overview)

    context = ""
    for fname, chunks in docs.items():
        context += f"\n\n### {fname}\n"
        context += "\n".join(chunks[:6])


    knowledge_prompt = f"""
From the following documents, summarize WHAT THE BOT KNOWS.
Group by:
- Products
- Pricing
- Policies
- Key facts

Return JSON.
Documents:
{context}
"""
    knowledge = analyze(knowledge_prompt)
    upload_json(tenant_id, "knowledge", knowledge)

    changes_prompt = f"""
Compare documents and detect:
- Old vs new values
- Conflicting information
- Latest authoritative info

Return JSON list.
Documents:
{context}
"""
    changes = analyze(changes_prompt)
    upload_json(tenant_id, "changes", changes)

    scope_prompt = f"""
Based on the documents, decide:
- What customers CAN ask
- What customers SHOULD NOT ask

Return JSON.
Documents:
{context}
"""
    scope = analyze(scope_prompt)
    upload_json(tenant_id, "customer_scope", scope)

    print("✅ Knowledge summary created successfully")


if __name__ == "__main__":
    tenant = input("Enter tenant_id: ").strip()
    generate_knowledge_summary(tenant)
