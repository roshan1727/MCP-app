import asyncio
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, Any
from fiori_mcp_client import FioriMCPClient
from app.router_agent import decide_tool


app = FastAPI()


class AgentRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    context_type: Optional[str] = "CustomPrompt"

@app.post("/agent/query")
async def agent_query(req: AgentRequest):
    """
    Single endpoint:
    - You send a natural language query (and optional session_id)
    - LLM decides which MCP tool to call
    - MCP tool is executed
    - Final result is returned
    """
    client = FioriMCPClient()
    try:
        await client.connect("fiori_mcp_server.py")

        # 1) Let LLM decide which tool + args
        routing = decide_tool(
            user_query=req.query,
            session_id=req.session_id,
            context_type=req.context_type,
        )

        tool_name: str = routing.get("tool")
        args: Dict[str, Any] = routing.get("args", {})

        if not tool_name:
            return {"error": "Router failed to choose a tool."}

        # 2) Call the chosen MCP tool
        result = await client.session.call_tool(tool_name, args)

        if not result.content:
            return {"tool": tool_name, "result": ""}

        # 3) Gather text blocks from MCP response
        text_chunks = []
        for block in result.content:
            if getattr(block, "type", None) == "text":
                text_chunks.append(block.text)

        final_text = "\n".join(text_chunks).strip()

        return {
            "tool": tool_name,
            "args_used": args,
            "result": final_text,
        }

    finally:
        await client.close()