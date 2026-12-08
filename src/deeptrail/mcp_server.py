"""Local stdio adapter for the DeepTrail client."""

from collections.abc import Callable
from importlib.metadata import version
import json
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from .client import DeepTrail, DeepTrailError


server = MCPServer("DeepTrail", version=version("deeptrail"), website_url="https://deeptrail.io", log_level="WARNING")
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True)


def _call(action: Callable[[DeepTrail], dict[str, Any]]) -> CallToolResult:
    try:
        data = action(DeepTrail())
    except (ValueError, DeepTrailError) as exc:
        return CallToolResult(content=[TextContent(type="text", text=str(exc))], is_error=True)
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(data))], structured_content=data,
    )


@server.tool(annotations=READ_ONLY)
def check_queue() -> CallToolResult:
    """Check whether DeepTrail is accepting new investigations. Uses no credits."""
    return _call(DeepTrail.check_queue)


@server.tool(annotations=ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True,
))
def create_investigation(
    input: Annotated[str, Field(description="Public profile URL, handle with platform, or name with context.")],
    depth: Annotated[int, Field(strict=True, ge=1, le=20, description="Investigation depth. Costs one credit per level.")],
    idempotency_key: Annotated[str, Field(description="A unique key saved with the input and depth before submission.")],
) -> CallToolResult:
    """Submit a credit-consuming investigation and return its admission receipt.

    The first admission costs one credit per depth level. For an uncertain
    admission, retry with the exact same input, depth, and saved key.
    Use the receipt's investigationId with get_investigation to read the job.
    """
    return _call(lambda client: client.create_investigation(input, depth, idempotency_key=idempotency_key))


@server.tool(annotations=READ_ONLY)
def get_investigation(
    investigation_id: Annotated[str, Field(description="Investigation ID from the admission receipt.")],
) -> CallToolResult:
    """Read job status and available results, including evidence and qualifications. Uses no credits."""
    return _call(lambda client: client.get_investigation(investigation_id))


def run() -> None:
    server.run(transport="stdio")
