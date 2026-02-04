from langgraph.graph import StateGraph, END
from dataclasses import dataclass

from brain.intent_ import classify_intent
from brain.tools_config import get_tool
from knowledge_base.kb_tool import make_rag_answer


@dataclass
class State:
    user_id: str     # tenant_id
    message: str
    intent: str = ""
    tool: str = ""
    answer: str = ""


def intent_node(state: State):
    """Step 1: Classify user intent"""
    state.intent = classify_intent(state.message)
    return state


def route_node(state: State):
    """Step 2: Decide which tool to run based on intent"""
    state.tool = get_tool(state.intent)
    return state


def faq_node(state: State):
    """Step 3: If intent = faq → run RAG retriever"""
    tenant_id = state.user_id

    answer = make_rag_answer(
        query=state.message,
        tenant_id=tenant_id
    )

    tenant_name = tenant_id.replace("_", " ").title()


    for brand in ["GalaxiQ", "Galaxiq", "GALAXIQ"]:
        answer = answer.replace(brand, tenant_name)

    state.answer = answer
    return state



def escalation_node(state: State):
    state.answer = (
        "I'm sorry you're facing an issue. "
        "Please contact our support team for further assistance."
    )
    return state



graph = StateGraph(State)

graph.add_node("intent", intent_node)
graph.add_node("router", route_node)
graph.add_node("faq", faq_node)
graph.add_node("escalation", escalation_node)

graph.set_entry_point("intent")


graph.add_edge("intent", "router")


graph.add_conditional_edges(
    "router",
    lambda state: state.tool,
    {
        "faq_db": "faq",        
        "escalation_tool": "escalation",
        "zoho": END,            
        "salesforce": END,
        "service_tool": END,
        None: END,              
    }
)


graph.add_edge("faq", END)


graph.add_edge("escalation", END)

app = graph.compile()
