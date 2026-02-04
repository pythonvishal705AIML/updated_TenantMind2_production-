import re
import os
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


ALLOWED_INTENTS = {
    "order_status",
    "refund",
    "cancel_order",
    "ticket_update",
    "faq",
    "escalation",   # NEW
}


def rule_filter(message: str):
    msg = message.lower().strip()

  
    if any(x in msg for x in [
        "angry", "not happy", "worst", "bad service", "very bad",
        "complaint", "disappointed", "irritated", "frustrated",
        "human support", "talk to a human", "call support",
        "need support", "bad experience",
        "fuck", "shit", "useless"
    ]):
        return "escalation"

  
    if any(x in msg for x in [
        "product", "products", "services", "service",
        "feature", "features",
        "pricing", "price", "cost", "plan", "plans",
        "offer", "offering", "policy", "information",
        "details", "help", "purpose",
        "how", "explain", "what is", "what do you offer"
    ]):
        return "faq"


    if any(x in msg for x in ["order", "delivery", "shipment", "tracking"]):
        return "order_status"


    if any(x in msg for x in ["refund", "return", "money back"]):
        return "refund"


    if "cancel order" in msg or "cancel my order" in msg:
        return "cancel_order"


    if any(x in msg for x in ["ticket", "case", "support id", "complaint id"]):
        return "ticket_update"

    # Nothing matched
    return None



def llm_fallback(message: str, rule_hint: str):

    prompt = f"""
You are an INTENT CLASSIFIER for a customer support assistant.

VALID INTENTS:
- order_status
- refund
- cancel_order
- ticket_update
- faq
- escalation

RULE HINT: "{rule_hint}"

CLASSIFICATION RULES:
- Always prefer rule_hint unless the message clearly belongs to another intent.
- If user is angry, abusive, frustrated, or asks to talk to a human → ALWAYS return "escalation".
- Questions about products, pricing, features → "faq".
- Anything related to order, delivery, shipment → "order_status".
- Must output ONLY ONE word which is one of the VALID INTENTS.
- Do NOT output reasoning or explanation.

USER MESSAGE:
\"\"\"{message}\"\"\"

Return only the intent:
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    intent = response.choices[0].message.content.strip().lower()

  
    intent = re.sub(r"[^a-z_]", "", intent)


    if intent not in ALLOWED_INTENTS:
        intent = rule_hint if rule_hint in ALLOWED_INTENTS else "faq"

    return intent



def classify_intent(message: str):
    rule_intent = rule_filter(message)

    # LLM fallback ALWAYS runs (rule gives hint)
    final_intent = llm_fallback(
        message=message,
        rule_hint=rule_intent if rule_intent else "none"
    )

    return final_intent
