import asyncio
import logging
from typing import Optional
from mcp.server.fastmcp import FastMCP
from app.agent_core import agentExec
from app.llm_core import llm


# Basic logging to stderr (safe for MCP stdio servers)
logging.basicConfig(level=logging.INFO)

# Initialize FastMCP server
mcp = FastMCP("fiori-agent-server")

# 🧮 TOOL 1 — Math Operations
@mcp.tool()
async def math_tool(
    operation: str,
    a: float,
    b: float
  ) -> str:
    """
    Perform basic math operations.
    Allowed operations: add, sub, mul, div
    """
    operation = operation.lower()

    try:
        if operation == "add" or operation =='sum':
            return str(a + b)
        elif operation == "sub":
            return str(a - b)
        elif operation == "mul":
            return str(a * b)
        elif operation == "div":
            if b == 0:
                return "Error: Division by zero"
            return str(a / b)
        else:
            return "Invalid operation. Use: add, sub, mul, div"

    except Exception as e:
        return f"Math error: {str(e)}"

# 🧠 TOOL 2 — Generic LLM Chat
@mcp.tool()
async def llm_chat(prompt: str) -> str:
    """
    Generic LLM chat call using your ChatOpenAI model.
    """
    try:
        response = llm.invoke(prompt)
        return response.content if hasattr(response, "content") else str(response)
    except Exception as e:
        return f"LLM error: {str(e)}"



# ---- MCP TOOL: run_fiori_query ---------------------------------
@mcp.tool()
async def run_fiori_query(
    prompt: str,
    session_id: str,
    context_type: str = "CustomPrompt",
  ) -> str:
    """
    Run the LangChain+HANA agent for a given Fiori session.

    Args:
        prompt: User prompt / question.
        session_id: Session id from Fiori app (used to read SESSIONINFO).
        context_type: E.g. "CustomPrompt" or other context type you already use.

    Returns:
        Agent's natural-language answer as a string.
    """
    # If agentExec is synchronous and may block, put it in a thread:
    loop = asyncio.get_running_loop()

    # For now, we pass `memory=None` – you can wire your actual memory object later.
    result = await loop.run_in_executor(
        None,
        lambda: agentExec(prompt, session_id, context_type, None)
    )

    # Ensure we always return a string
    return str(result)

def main():
    # Run MCP server over stdio (typically started by host / client)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()