import json
from typing import Any, Dict, Optional

from app.llm_core import llm


# Strict vendor keyword rule list
VENDOR_KEYWORDS = [
    "vendor",
    "supplier",
    "vendor onboarding",
    "supplier onboarding",
    "vendor creation",
    "procurement vendor",
    "vendor details",
    "supplier details",
    "vendor status",
    "onboard vendor",
    "business partner",
    "bp vendor",
]


ROUTER_INSTRUCTIONS = """
You are a strict tool-routing classifier for an SAP Fiori backend.

Your ONLY job is to classify the user's prompt into EXACTLY ONE of the following tools:

TOOLS:
1) math_tool
   - Use ONLY for pure arithmetic expressions or explicit math requests.
   - Args: {operation, a, b}

2) llm_chat
   - Use for general questions, explanations, definitions, or anything NOT related to SAP business data.
   - Args: {prompt}

3) run_fiori_query
   - Use ONLY when the user asks something related to:
     - vendor
     - supplier
     - vendor onboarding
     - procurement vendors
     - vendor details
     - vendor status
     - supplier details
     - business partners
     - BP vendor
   - Args: {prompt, session_id, context_type}

CLASSIFICATION RULES:
- If the user's intent is about vendors/suppliers/business partners in ANY way → choose run_fiori_query.
- If the user's intent is math OR an equation → choose math_tool.
- Otherwise choose llm_chat.

RESPONSE FORMAT:
Return ONLY valid JSON:
{"tool": "<toolname>", "args": {...}}

No markdown. No explanation. No comments. Only JSON.
"""

def contains_vendor_keyword(query: str) -> bool:
    q = query.lower()
    return any(k in q for k in VENDOR_KEYWORDS)


def decide_tool(
    user_query: str,
    session_id: Optional[str] = None,
    context_type: Optional[str] = "CustomPrompt",
) -> Dict[str, Any]:
    """
    LLM-based routing using ONLY the prompt (no extra context).
    Strict vendor → run_fiori_query enforcement.
    """

    # ---------------------------------------------
    # 1) Hard rule: Vendor-related prompts
    # ---------------------------------------------
    if contains_vendor_keyword(user_query):
        return {
            "tool": "run_fiori_query",
            "args": {
                "prompt": user_query,
                "session_id": session_id,
                "context_type": context_type
            }
        }

    # ---------------------------------------------
    # 2) Otherwise ask the LLM to route
    # ---------------------------------------------
    prompt = (
        ROUTER_INSTRUCTIONS
        + "\n\nUser prompt:\n"
        + user_query
        + "\n\nReturn ONLY the JSON now."
    )

    response = llm.invoke(prompt)
    text = getattr(response, "content", str(response)).strip()

    # ---------------------------------------------
    # Extract JSON safely
    # ---------------------------------------------
    try:
        first = text.find("{")
        last = text.rfind("}")
        json_str = text[first:last+1] if first != -1 and last != -1 else text

        data = json.loads(json_str)

        tool = data.get("tool")
        args = data.setdefault("args", {})

        # Inject prompt if missing
        if "prompt" not in args:
            args["prompt"] = user_query

        # Inject session context only for run_fiori_query
        if tool == "run_fiori_query":
            args.setdefault("session_id", session_id)
            args.setdefault("context_type", context_type)

        return data

    except Exception:
        # If JSON parse fails → fallback to llm_chat
        return {
            "tool": "llm_chat",
            "args": {"prompt": user_query}
        }
