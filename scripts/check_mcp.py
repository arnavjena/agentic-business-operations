"""Exercise the real stdio interface from a separate MCP client process."""

import sys, asyncio, json, os
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.tools"], env={**os.environ}
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert {t.name for t in tools.tools} == {"monthly", "breakdown"}
            result = await client.call_tool("monthly", {"scope": "West"})
            assert len(json.loads(result.content[0].text)["rows"]) == 48
            print("MCP handshake, discovery and West ledger request passed")


if __name__ == "__main__":
    asyncio.run(main())
