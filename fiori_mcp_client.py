import asyncio
from contextlib import AsyncExitStack
from typing import Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class FioriMCPClient:
    def __init__(self):
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect(self, server_script_path: str = "fiori_mcp_server.py"):
        """Start the MCP server (Python) and open a session."""
        server_params = StdioServerParameters(
            command="python",
            args=[server_script_path],
            env=None,
        )

        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self.stdio, self.write = stdio_transport

        self.session = await self.exit_stack.enter_async_context(
            ClientSession(self.stdio, self.write)
        )
        await self.session.initialize()

        # Optional: list tools
        tools_response = await self.session.list_tools()
        tool_names = [t.name for t in tools_response.tools]
        print("Connected to MCP server. Tools:", tool_names)

    async def run_query(
        self,
        prompt: str,
        session_id: str,
        context_type: str = "CustomPrompt",
    ) -> str:
        """Call the run_fiori_query MCP tool and return its result."""
        if not self.session:
            raise RuntimeError("MCP session not initialized. Call connect() first.")

        # Arguments must match the tool function parameters
        args = {
            "prompt": prompt,
            "session_id": session_id,
            "context_type": context_type,
        }

        result = await self.session.call_tool("run_fiori_query", args)
        # result.content is a list of content blocks (usually type="text")
        if not result.content:
            return ""

        # Concatenate any text blocks
        texts = []
        for block in result.content:
            if getattr(block, "type", None) == "text":
                texts.append(block.text)
        return "\n".join(texts)

    async def close(self):
        await self.exit_stack.aclose()




if __name__ == "__main__":
    asyncio.run(_demo())
