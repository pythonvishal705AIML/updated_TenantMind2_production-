from knowledge_base.retriever import retrieve
from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

OPENAI_MODEL = "gpt-4o-mini"


def make_rag_answer(query: str, tenant_id: str):
    """Unified RAG answer generator."""

    results = retrieve(tenant_id=tenant_id, query=query, top_k=4)

    if not results:
        return "No knowledge exists for this tenant yet. Upload documents first."

    context = "\n\n".join([r["chunk"] for r in results])

    prompt = f"""
You are a helpful support bot for tenant '{tenant_id}'.
Answer using ONLY the provided knowledge.
Keep the answer short (2–4 sentences).

Knowledge:
{context}

User Question:
{query}

Answer:
"""

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You answer based only on provided context."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content.strip()
