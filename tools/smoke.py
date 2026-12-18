"""Exercise all tools through the standard MCP client."""

import asyncio
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def smoke(server):
    params = StdioServerParameters(command=sys.executable, args=["-B", str(server)])
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        tools = (await client.list_tools()).tools
        assert len(tools) == 5 and all(t.annotations.readOnlyHint for t in tools)

        async def call(name, **args):
            response = await client.call_tool(name, args)
            assert not response.isError, response.content
            return response.structuredContent

        size = await call(
            "check_print_size", width_px=2400, height_px=3600, width=8, height=10
        )
        assert size["fill"]["crop_px_per_side"]["top"] == 300
        assert (await call("plan_audio_size", duration_seconds=600, max_mb=10))[
            "candidate_kbps"
        ] == 112
        assert (
            await call(
                "check_audio_sync",
                video_start=2,
                audio_start=1.8,
                video_end=602,
                audio_end=602.1,
            )
        )["residual_late_ms_after_shift"] == 300
        result = await call(
            "compare_hdr_tags", original_transfer="HLG", export_transfer="bt709"
        )
        assert result["original"] == "hdr" and result["export"] == "sdr"
        order = await call("check_scan_order", names=["scan10.pdf", "scan2.pdf"])
        assert order["sorted_names"] == ["scan2.pdf", "scan10.pdf"]
        assert (
            await client.call_tool("check_scan_order", {"names": ["../a.pdf"]})
        ).isError
        assert (
            await client.call_tool(
                "check_print_size",
                {"width_px": 0, "height_px": 600, "width": 2, "height": 3},
            )
        ).isError
        print("MCP passed:", sorted(t.name for t in tools))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "server.py"
    )
    asyncio.run(smoke(path.resolve()))
