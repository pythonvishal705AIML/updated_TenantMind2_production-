# import os
# import json
# import psycopg2
# import logging
# from datetime import datetime
# from typing import Dict, Any
# from google.cloud import storage
# from openai import OpenAI
# from dotenv import load_dotenv

# # Configure logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s'
# )
# logger = logging.getLogger(__name__)

# load_dotenv()

# # Configuration
# BUCKET_NAME = os.getenv("GCS_BUCKET", "rag-tenants-galaxiq")
# TENANT_ROOT = "tenants"
# OPENAI_MODEL = "gpt-4o-mini"

# # Database config
# PG_CONFIG = {
#     'host': os.getenv("PG_HOST"),
#     'port': int(os.getenv("PG_PORT", 5432)),
#     'database': os.getenv("PG_DATABASE"),
#     'user': os.getenv("PG_USER"),
#     'password': os.getenv("PG_PASSWORD"),
#     'sslmode': 'require'
# }

# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# class KnowledgeSummaryBuilder:
#     """Builds comprehensive knowledge summaries from tenant documents."""
    
#     def __init__(self, tenant_id: str):
#         self.tenant_id = tenant_id
#         self.storage_client = storage.Client()
#         self.bucket = self.storage_client.bucket(BUCKET_NAME)
        
#     def fetch_documents(self) -> Dict[str, Dict[str, Any]]:
#         """Fetch all documents with metadata for a tenant."""
#         try:
#             conn = psycopg2.connect(**PG_CONFIG)
#             cur = conn.cursor()
            
#             cur.execute("""
#                 SELECT 
#                     filename,
#                     chunk,
#                     created_at
#                 FROM documents
#                 WHERE tenant_id = %s
#                 ORDER BY filename, created_at;
#             """, (self.tenant_id,))
            
#             rows = cur.fetchall()
#             cur.close()
#             conn.close()
            
#             # Organize by document
#             docs = {}
#             for fname, chunk, created_at in rows:
#                 if fname not in docs:
#                     docs[fname] = {
#                         'chunks': [],
#                         'created_at': created_at.isoformat() if created_at else None
#                     }
#                 docs[fname]['chunks'].append(chunk)
            
#             logger.info(f"Fetched {len(docs)} documents")
#             return docs
            
#         except Exception as e:
#             logger.error(f"Database error: {e}")
#             raise
    
#     def smart_truncate_context(self, docs: Dict[str, Dict], max_chars: int = 50000) -> str:
#         """Create optimized context that fits within token limits."""
#         context_parts = []
#         total_chars = 0
        
#         for fname, doc_data in docs.items():
#             chunks = doc_data['chunks']
            
#             header = f"\n{'='*60}\nDocument: {fname}\n{'='*60}\n"
            
#             # Intelligent sampling
#             num_chunks = len(chunks)
#             if num_chunks <= 10:
#                 selected_chunks = chunks
#             elif num_chunks <= 50:
#                 selected_chunks = chunks[:5] + chunks[num_chunks//2-2:num_chunks//2+3] + chunks[-5:]
#             else:
#                 selected_chunks = (
#                     chunks[:8] +
#                     chunks[num_chunks//3-2:num_chunks//3+2] +
#                     chunks[2*num_chunks//3-2:2*num_chunks//3+2] +
#                     chunks[-8:]
#                 )
            
#             doc_text = header + "\n\n".join(selected_chunks)
            
#             if total_chars + len(doc_text) > max_chars:
#                 break
            
#             context_parts.append(doc_text)
#             total_chars += len(doc_text)
        
#         return "\n".join(context_parts)
    
#     def call_openai(self, prompt: str) -> Dict[str, Any]:
#         """Make OpenAI API call with proper error handling."""
#         try:
#             response = client.chat.completions.create(
#                 model=OPENAI_MODEL,
#                 messages=[
#                     {
#                         "role": "system",
#                         "content": "You are an expert knowledge base analyzer. Return valid JSON only."
#                     },
#                     {"role": "user", "content": prompt}
#                 ],
#                 temperature=0.2,
#                 response_format={"type": "json_object"}
#             )
            
#             content = response.choices[0].message.content.strip()
#             return json.loads(content)
            
#         except Exception as e:
#             logger.error(f"OpenAI API error: {e}")
#             return {"error": str(e)}
    
#     def upload_to_gcs(self, name: str, data: Dict[str, Any]) -> None:
#         """Upload JSON data to Google Cloud Storage."""
#         try:
#             path = f"{TENANT_ROOT}/{self.tenant_id}/knowledge_summary/{name}.json"
#             blob = self.bucket.blob(path)
            
#             blob.upload_from_string(
#                 json.dumps(data, indent=2, ensure_ascii=False),
#                 content_type="application/json"
#             )
#             logger.info(f"✅ Uploaded {name}.json")
            
#         except Exception as e:
#             logger.error(f"GCS upload error for {name}: {e}")
#             raise
    
#     def generate_complete_summary(self, docs: Dict[str, Dict], context: str) -> Dict[str, Any]:
#         """Generate ONE comprehensive summary with all information."""
        
#         total_chunks = sum(len(d['chunks']) for d in docs.values())
        
#         prompt = f"""Analyze these documents and create a COMPLETE knowledge base summary for a chatbot.

# This summary will help the client understand exactly what information their chatbot has access to.

# Extract and organize ALL information into these sections:

# 1. **Overview Statistics**
#    - Total documents, chunks, size

# 2. **Knowledge Coverage** - What the bot knows about:
#    - Products/Services (with features, descriptions)
#    - Pricing (all costs, plans, discounts)
#    - Policies (returns, warranties, terms)
#    - Procedures (how-to guides, steps)
#    - Support Information (contact, hours)
#    - Important Facts (dates, limits, numbers)

# 3. **Bot Capabilities** - What questions can the bot answer?
#    - List 10-15 example questions the bot CAN answer
#    - Topics the bot has good coverage on

# 4. **Limitations** - What the bot CANNOT answer
#    - Missing information
#    - Topics not covered
#    - Questions that need human support

# 5. **Data Quality Issues** (if any)
#    - Contradictions between documents
#    - Outdated information
#    - Incomplete information

# Return this EXACT JSON structure:
# {{
#   "overview": {{
#     "total_documents": {len(docs)},
#     "total_chunks": {total_chunks},
#     "documents": [
#       {{"filename": "...", "size_kb": "...", "uploaded_at": "..."}}
#     ],
#     "generated_at": "..."
#   }},
#   "knowledge_coverage": {{
#     "products_and_services": [
#       {{"name": "...", "description": "...", "features": ["..."]}}
#     ],
#     "pricing": [
#       {{"item": "...", "price": "...", "details": "..."}}
#     ],
#     "policies": [
#       {{"type": "...", "summary": "..."}}
#     ],
#     "procedures": [
#       {{"task": "...", "overview": "..."}}
#     ],
#     "support_info": {{
#       "contact_methods": ["..."],
#       "hours": "...",
#       "other": "..."
#     }},
#     "key_facts": {{}}
#   }},
#   "bot_capabilities": {{
#     "can_answer_questions": ["question 1?", "question 2?"],
#     "strong_topics": ["topic1", "topic2"],
#     "confidence_level": "high|medium|low"
#   }},
#   "limitations": {{
#     "cannot_answer": ["what bot cannot do"],
#     "missing_information": ["what's not in documents"],
#     "needs_human_support": ["complex cases requiring human"]
#   }},
#   "quality_issues": {{
#     "contradictions": [
#       {{"issue": "...", "documents": ["..."], "recommendation": "..."}}
#     ],
#     "outdated_info": ["..."],
#     "incomplete_areas": ["..."]
#   }},
#   "recommendations": ["suggestion 1", "suggestion 2"]
# }}

# Documents:
# {context}
# """
        
#         return self.call_openai(prompt)
    
#     def generate_client_report(self, summary: Dict[str, Any]) -> Dict[str, Any]:
#         """Generate a client-friendly HTML-style report structure."""
        
#         prompt = f"""Based on this knowledge base analysis, create a simple, client-friendly summary.

# Write in clear business language that a non-technical client can understand.

# Knowledge Base Data:
# {json.dumps(summary, indent=2)}

# Return JSON:
# {{
#   "executive_summary": "2-3 sentence overview of what the chatbot knows",
#   "key_highlights": [
#     "✅ Bot can handle X types of questions",
#     "✅ Coverage includes: ...",
#     "⚠️ Any important limitations"
#   ],
#   "knowledge_breakdown": {{
#     "products": "Brief summary of product coverage",
#     "pricing": "Brief summary of pricing info",
#     "policies": "Brief summary of policies",
#     "support": "Brief summary of support info"
#   }},
#   "bot_readiness": {{
#     "status": "ready|needs_improvement|incomplete",
#     "score": "X/10",
#     "reasoning": "why this score"
#   }},
#   "action_items": [
#     "What client should do to improve bot (if anything)"
#   ]
# }}
# """
        
#         return self.call_openai(prompt)
    
#     def generate_summary(self) -> None:
#         """Main method to generate knowledge summary - ONLY 2 files."""
#         logger.info(f"🧠 Starting knowledge summary for tenant: {self.tenant_id}")
        
#         try:
#             # Fetch documents
#             docs = self.fetch_documents()
#             if not docs:
#                 logger.warning("⚠️  No documents found")
#                 return
            
#             # Build context
#             logger.info("📝 Building context...")
#             context = self.smart_truncate_context(docs)
            
#             # Generate complete technical summary
#             logger.info("🗺️  Analyzing knowledge base...")
#             complete_summary = self.generate_complete_summary(docs, context)
#             self.upload_to_gcs("knowledge_summary", complete_summary)
            
#             # Generate client-friendly report
#             logger.info("📊 Creating client report...")
#             client_report = self.generate_client_report(complete_summary)
#             self.upload_to_gcs("client_report", client_report)
            
#             logger.info("✅ Generated 2 files:")
#             logger.info(f"   1. knowledge_summary.json (complete technical details)")
#             logger.info(f"   2. client_report.json (executive summary for client)")
            
#         except Exception as e:
#             logger.error(f"❌ Error: {e}")
#             raise


# def main():
#     """CLI entry point."""
#     print("\n" + "="*60)
#     print("🤖 Knowledge Base Summary Generator")
#     print("="*60 + "\n")
    
#     tenant_id = input("Enter tenant_id: ").strip()
    
#     if not tenant_id:
#         print("❌ Tenant ID is required")
#         return
    
#     print("\n")
#     builder = KnowledgeSummaryBuilder(tenant_id)
#     builder.generate_summary()


# if __name__ == "__main__":
#     main()



import os
import json
import psycopg2
import logging
from datetime import datetime
from typing import Dict, Any, List
from google.cloud import storage
from openai import OpenAI
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()

# Configuration
BUCKET_NAME = os.getenv("GCS_BUCKET", "rag-tenants-galaxiq")
TENANT_ROOT = "tenants"
OPENAI_MODEL = "gpt-4o-mini"

# Database config
PG_CONFIG = {
    'host': os.getenv("PG_HOST"),
    'port': int(os.getenv("PG_PORT", 5432)),
    'database': os.getenv("PG_DATABASE"),
    'user': os.getenv("PG_USER"),
    'password': os.getenv("PG_PASSWORD"),
    'sslmode': 'require'
}

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class SimpleKnowledgeSummarizer:
    """Creates simple summaries of document chunks."""
    
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.storage_client = storage.Client()
        self.bucket = self.storage_client.bucket(BUCKET_NAME)
        
    def fetch_documents(self) -> Dict[str, List[str]]:
        """Fetch all document chunks."""
        try:
            conn = psycopg2.connect(**PG_CONFIG)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT filename, chunk
                FROM documents
                WHERE tenant_id = %s
                ORDER BY filename;
            """, (self.tenant_id,))
            
            rows = cur.fetchall()
            cur.close()
            conn.close()
            
            # Organize by document
            docs = {}
            for fname, chunk in rows:
                docs.setdefault(fname, []).append(chunk)
            
            logger.info(f"Fetched {len(docs)} documents with {sum(len(chunks) for chunks in docs.values())} chunks")
            return docs
            
        except Exception as e:
            logger.error(f"Database error: {e}")
            raise
    
    def sample_chunks(self, chunks: List[str], max_samples: int = 15) -> List[str]:
        """Take representative samples from chunks."""
        num_chunks = len(chunks)
        
        if num_chunks <= max_samples:
            return chunks
        
        # Take from beginning, middle, and end
        step = num_chunks // max_samples
        sampled = []
        for i in range(0, num_chunks, step):
            if len(sampled) < max_samples:
                sampled.append(chunks[i])
        
        return sampled
    
    def call_openai(self, prompt: str) -> Dict[str, Any]:
        """Make OpenAI API call."""
        try:
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a document summarizer. Return valid JSON only."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content.strip()
            return json.loads(content)
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return {"error": str(e)}
    
    def summarize_document(self, filename: str, chunks: List[str]) -> Dict[str, Any]:
        """Summarize what information is in a document."""
        
        # Sample chunks
        sampled_chunks = self.sample_chunks(chunks, max_samples=15)
        chunks_text = "\n\n---\n\n".join(sampled_chunks)
        
        prompt = f"""Analyze these text chunks from document "{filename}" and create a simple summary.

Just describe WHAT KIND OF INFORMATION is present - don't extract specific details.

For example:
- "Contains sections about legal definitions and terms"
- "Discusses procedures for certification authorities"
- "Includes penalties and offenses information"
- "Covers rules about electronic signatures"

Answer these questions:
1. What is this document about? (general topic)
2. What main sections or topics are covered?
3. What type of information does it contain? (definitions, procedures, rules, examples, etc.)
4. What would someone learn from reading this?

Return JSON:
{{
  "document_name": "{filename}",
  "main_topic": "what is this document about in 1-2 sentences",
  "content_type": "legal|technical|educational|product|guide|reference|other",
  "sections_covered": [
    "section/topic 1",
    "section/topic 2",
    "section/topic 3"
  ],
  "information_types": [
    "definitions",
    "procedures",
    "rules",
    "examples",
    "etc"
  ],
  "key_themes": [
    "theme 1",
    "theme 2",
    "theme 3"
  ],
  "summary": "2-3 sentence description of what this document contains"
}}

Document chunks:
{chunks_text}
"""
        
        return self.call_openai(prompt)
    
    def create_overall_summary(self, doc_summaries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create overall summary of all documents."""
        
        prompt = f"""Based on these document summaries, create an overall knowledge base summary.

Document Summaries:
{json.dumps(doc_summaries, indent=2)}

Create a summary that tells the client:
1. What kind of knowledge base is this?
2. What main topics are covered?
3. What can a chatbot answer using this information?

Return JSON:
{{
  "knowledge_base_type": "what kind of knowledge base is this",
  "main_topics": [
    "main topic 1",
    "main topic 2",
    "main topic 3"
  ],
  "content_categories": [
    "category 1",
    "category 2"
  ],
  "bot_capabilities": [
    "Bot can answer questions about...",
    "Bot can explain...",
    "Bot can help with..."
  ],
  "example_questions": [
    "Example question 1?",
    "Example question 2?",
    "Example question 3?"
  ],
  "overall_summary": "3-4 sentences describing the entire knowledge base"
}}
"""
        
        return self.call_openai(prompt)
    
    def upload_to_gcs(self, name: str, data: Dict[str, Any]) -> None:
        """Upload JSON to GCS."""
        try:
            path = f"{TENANT_ROOT}/{self.tenant_id}/knowledge_summary/{name}.json"
            blob = self.bucket.blob(path)
            
            blob.upload_from_string(
                json.dumps(data, indent=2, ensure_ascii=False),
                content_type="application/json"
            )
            logger.info(f"✅ Uploaded {name}.json")
            
        except Exception as e:
            logger.error(f"GCS upload error: {e}")
            raise
    
    def generate_summary(self) -> None:
        """Generate simple knowledge summaries."""
        logger.info(f"🧠 Starting summary generation for tenant: {self.tenant_id}")
        
        try:
            # Fetch documents
            docs = self.fetch_documents()
            if not docs:
                logger.warning("⚠️  No documents found")
                return
            
            # Summarize each document
            logger.info(f"📄 Summarizing {len(docs)} documents...")
            doc_summaries = []
            
            for idx, (filename, chunks) in enumerate(docs.items(), 1):
                logger.info(f"   [{idx}/{len(docs)}] Processing {filename}...")
                summary = self.summarize_document(filename, chunks)
                doc_summaries.append(summary)
            
            # Create overview with stats
            overview = {
                "tenant_id": self.tenant_id,
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "total_documents": len(docs),
                "total_chunks": sum(len(chunks) for chunks in docs.values()),
                "documents": [
                    {
                        "filename": fname,
                        "chunk_count": len(chunks),
                        "summary": next((s for s in doc_summaries if s.get("document_name") == fname), {})
                    }
                    for fname, chunks in docs.items()
                ]
            }
            
            # Create overall summary
            logger.info("📊 Creating overall summary...")
            overall = self.create_overall_summary(doc_summaries)
            
            # Combine into final output
            final_summary = {
                **overview,
                "overall_analysis": overall
            }
            
            # Upload
            self.upload_to_gcs("knowledge_summary", final_summary)
            
            logger.info("✅ Summary generated successfully!")
            logger.info(f"📦 File: gs://{BUCKET_NAME}/{TENANT_ROOT}/{self.tenant_id}/knowledge_summary/knowledge_summary.json")
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            raise


def main():
    """CLI entry point."""
    print("\n" + "="*60)
    print("🤖 Simple Knowledge Base Summarizer")
    print("="*60 + "\n")
    
    tenant_id = input("Enter tenant_id: ").strip()
    
    if not tenant_id:
        print("❌ Tenant ID is required")
        return
    
    print("\n")
    summarizer = SimpleKnowledgeSummarizer(tenant_id)
    summarizer.generate_summary()


if __name__ == "__main__":
    main()