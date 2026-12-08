from importlib.util import find_spec
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


# Run the installed CLI over stdio with only outbound HTTP replaced.
MOCK_SERVER = r"""
import json
from unittest.mock import patch

import httpx

from deeptrail.cli import main

def handle(request):
    assert request.headers['Authorization'] == 'Bearer fixture-key'
    if request.url.path == '/api/v1/queue':
        return httpx.Response(200, json={'status': 'accepting'})
    if request.url.path == '/api/v1/investigations':
        assert request.method == 'POST'
        assert request.headers['Idempotency-Key'] == 'saved-key'
        assert json.loads(request.content) == {'input': '@fictional on Instagram', 'depth': 1}
        return httpx.Response(202, json={'data': {'investigationId': 'case_fixture', 'creditsCharged': 1}})
    assert request.url.path == '/api/v1/investigations/case_fixture'
    return httpx.Response(200, json={'data': {'status': 'completed', 'result': {'evidence': []}}})

with httpx.Client(transport=httpx.MockTransport(handle)) as http, patch('httpx.stream', http.stream):
    raise SystemExit(main(['mcp']))
"""


@unittest.skipUnless(find_spec("mcp"), "Install deeptrail[mcp] to run the MCP test")
class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_discovery_and_calls(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        for key in ("", "fixture-key"):
            with self.subTest(key_present=bool(key)), TemporaryDirectory() as temp:
                server = StdioServerParameters(
                    command=sys.executable, args=["-c", MOCK_SERVER], env={"DEEPTRAIL_API_KEY": key},
                )
                with (Path(temp) / "stderr").open("w+") as log:
                    async with stdio_client(server, errlog=log) as (reader, writer):
                        async with ClientSession(reader, writer, read_timeout_seconds=12) as session:
                            await session.initialize()
                            listed = await session.list_tools()
                            self.assertEqual({tool.name for tool in listed.tools}, {
                                "check_queue", "create_investigation", "get_investigation",
                            })
                            queue = await session.call_tool("check_queue", {})
                            if not key:
                                self.assertTrue(queue.is_error)
                                self.assertIn("DEEPTRAIL_API_KEY", queue.content[0].text)
                                continue
                            self.assertEqual(queue.structured_content, {"status": "accepting"})
                            start = await session.call_tool("create_investigation", {
                                "input": "@fictional on Instagram", "depth": 1, "idempotency_key": "saved-key",
                            })
                            self.assertEqual(start.structured_content, {
                                "investigationId": "case_fixture", "creditsCharged": 1,
                            })
                            status = await session.call_tool("get_investigation", {
                                "investigation_id": start.structured_content["investigationId"],
                            })
                            self.assertEqual(status.structured_content, {
                                "status": "completed", "result": {"evidence": []},
                            })
                    log.seek(0)
                    self.assertNotIn("fixture-key", log.read())
