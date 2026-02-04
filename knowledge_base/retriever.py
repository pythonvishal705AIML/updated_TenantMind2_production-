import os
import psycopg2
from openai import OpenAI

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def embed(text: str):
    """Generate 1536-d embedding."""
    res = client.embeddings.create(
        model=EMBED_MODEL,
        input=text
    )
    return res.data[0].embedding


def retrieve(tenant_id: str, query: str, top_k: int = 5):
    """Tenant-aware RAG retrieval (FAQ + Documents)."""

    query_vec = embed(query)

    conn = psycopg2.connect(
        host=os.getenv("PG_HOST"),
        port=os.getenv("PG_PORT"),
        dbname=os.getenv("PG_DATABASE"),
        user=os.getenv("PG_USER"),
        password=os.getenv("PG_PASSWORD"),
    )
    cur = conn.cursor()

    sql = """
        SELECT 
            filename,
            chunk,
            metadata,
            1 - (embedding <=> %s::vector) AS score
        FROM documents
        WHERE tenant_id = %s
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
    """

    cur.execute(sql, (query_vec, tenant_id, query_vec, top_k))
    rows = cur.fetchall()

    cur.close()
    conn.close()

    results = []
    for filename, chunk, metadata, score in rows:
        results.append({
            "filename": filename,
            "chunk": chunk,
            "metadata": metadata,
            "semantic_score": float(score)
        })

    return results
