TOOL_MAP = {
    "order_status": "order_tool",
    "refund": "refund_tool",
    "cancel_order": "cancel_tool",
    "faq": "faq_db",              # will call RAG
    "escalation": "escalation_tool"
}

def get_tool(intent: str):
    return TOOL_MAP.get(intent, "faq_db")
