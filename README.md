# DeepTrail

<!-- mcp-name: io.github.deeptrailio/deeptrail -->

### Your AI investigator for online profiles.

[DeepTrail](https://deeptrail.io) follows public clues, compares sources, and brings profiles, connections, and activity into an evidence-backed investigation. Explore the relationship network, inspect supporting observations, and distinguish observed findings from inferred connections.

[Website](https://deeptrail.io) · [API documentation](https://deeptrail.io/docs) · [Dashboard](https://deeptrail.io/dashboard) · [Use cases](https://deeptrail.io/use-cases)

## Follow a trail

1. **Start with a clue.** On the website, enter a public profile link, username with its platform, or name with context. Choose Flash or Deep.
2. **Explore the connections.** Follow the investigation map as public-source findings arrive. Open profiles, relationships, and dated activity for context.
3. **Inspect the evidence.** Trace conclusions to supporting sources and review qualifications, conflicting observations, and unresolved questions.

Flash offers fast, comprehensive investigation. Deep provides more extensive exploration and cross-checking. Both keep the same evidence standards; neither guarantees findings or identity certainty.

## Build with the API

Integrate structured online profile investigations into applications, research tools, and agent workflows.

- Start from a public profile URL, handle with its platform, or name with context.
- Choose any integer depth from **1–20**, at **one shared credit per level**.
- Submit once, receive a durable job receipt, and follow progress through polling or SSE.
- Retrieve the full Website 2.0 result, including entities, relationships, activity, claims, sources, evidence, coverage, and warnings.
- Recover the same investigation across disconnects without another purchase.
- Check queue availability before submitting with the optional read-only `GET /api/v1/queue`.

Get an API key from the [dashboard](https://deeptrail.io/dashboard). Keep it server-side and set `DEEPTRAIL_API_KEY` in your environment:

```bash
# Save this key and exact body before submission; reuse both on retry.
curl --request POST 'https://deeptrail.io/api/v1/investigations' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header 'Content-Type: application/json' \
  --header "Idempotency-Key: $DEEPTRAIL_IDEMPOTENCY_KEY" \
  --data '{"input":"@ada.vale.demo on Instagram","depth":5}'
```

Set and save a unique `DEEPTRAIL_IDEMPOTENCY_KEY` before submitting, and replace the fictional clue with your intended subject. Save the `202` receipt and use its `statusUrl` or `eventsUrl` to follow that job.

Download the [agent skill bundle](https://deeptrail.io/docs/deeptrail-api-skill.zip), or give your agent the [SKILL.md](https://deeptrail.io/docs/SKILL.md).

Read the [complete API reference](API.md) or [online documentation](https://deeptrail.io/docs). A [dependency-free Node.js example](https://deeptrail.io/docs/deeptrail-api.mjs) includes saved requests, idempotent recovery, polling, and streaming.

## Python SDK and CLI

[![PyPI version](https://img.shields.io/pypi/v/deeptrail)](https://pypi.org/project/deeptrail/)

The `deeptrail` package requires Python 3.11 or later. Install from PyPI with `python -m pip install deeptrail`, or install from the repository root with `python -m pip install .`.

Set `DEEPTRAIL_API_KEY` to your dashboard key. Check queue availability with the SDK or `deeptrail queue`.

```python
from deeptrail import DeepTrail

print(DeepTrail().check_queue())
```

See the [SDK and CLI guide](https://github.com/deeptrailio/deeptrail/blob/main/API.md#python-sdk) for submitting, recovering, and streaming investigations.

## Local MCP server

[![MCPServers.org listing](https://img.shields.io/badge/MCPServers.org-listed-2563eb)](https://mcpservers.org/servers/deeptrailio/deeptrail)
[![Official MCP Registry listing](https://img.shields.io/badge/Official_MCP_Registry-listed-2563eb)](https://registry.modelcontextprotocol.io/?q=io.github.deeptrailio%2Fdeeptrail)

Install the MCP extra from PyPI with `python -m pip install 'deeptrail[mcp]'`, or install from the repository root with `python -m pip install '.[mcp]'`.

Configure your MCP host to launch `deeptrail mcp` over stdio and pass `DEEPTRAIL_API_KEY` through its environment or secret settings. Use the absolute path to the installed executable if the host cannot find it on `PATH`.

The server can check queue availability, submit an investigation with a saved idempotency key, and read its status and results. Submission costs one credit per depth level. See the [MCP setup guide](https://github.com/deeptrailio/deeptrail/blob/main/API.md#local-mcp-server) and [registry manifest](https://github.com/deeptrailio/deeptrail/blob/main/server.json).

## Credits that work across web and API

Investigations use a shared credit wallet. A subscription is not a prerequisite: individual credit purchases and valid promotional credits can fund both website and API investigations. Backend authentication, available credits, account restrictions, and applicable limits govern admission. See [current pricing](https://deeptrail.io/pricing) for plans and credit purchases.

## Built for thoughtful investigation

Investigate an online profile, examine a public claim, review your own footprint, or prepare for a potential collaboration. DeepTrail organizes public-source context and evidence; uncertain matches remain uncertain. Review material findings at their sources before relying on them.

[Responsible use](https://deeptrail.io/responsible-use) · [Privacy](https://deeptrail.io/privacy) · [Enterprise](https://enterprise.deeptrail.io)
