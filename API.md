# DeepTrail API reference

Build evidence-backed online profile investigations into your application.

- Website documentation: [deeptrail.io/docs](https://deeptrail.io/docs)
- API origin: `https://deeptrail.io`
- Collection: `/api/v1/investigations`
- API keys: [Dashboard](https://deeptrail.io/dashboard)
- Agent skill: [ZIP bundle](https://deeptrail.io/docs/deeptrail-api-skill.zip) · [SKILL.md](https://deeptrail.io/docs/SKILL.md) · [agent-readable index](https://deeptrail.io/llms.txt)
- Runnable integration: [deeptrail-api.mjs](https://deeptrail.io/docs/deeptrail-api.mjs) · Node.js 22+, no dependencies

## Authentication and credits

Send `Authorization: Bearer <DeepTrail API key>` on every request. Keep keys server-side, outside URLs, public bundles and logs. Keys belonging to one account share credits, ownership and quotas; rotating a key in that account preserves access.

Investigations use shared credits. A subscription or purchased plan is not required: individual credit purchases and valid promotional credits also fund investigations. The backend checks authentication, account restrictions, credit sufficiency and quotas. Reading an admitted job does not require a positive remaining balance.

## Endpoints

| Method | Path | Response |
| --- | --- | --- |
| POST | `/api/v1/investigations` | 202 JSON admission receipt |
| GET | `/api/v1/investigations/{id}` | 200 JSON status and terminal result |
| GET | `/api/v1/investigations/{id}/events` | 200 text/event-stream |
| GET | `/api/v1/queue` | 200 JSON queue availability |

POST admits a durable job immediately after admission commits, without waiting for research or acquiring a stream slot. Polling and streaming follow the same job. Disconnects never cancel or rerun it.

## Check queue availability

Optionally check availability before submitting. Send a Bearer API key to read the current queue status. The response is `{"status":"accepting"}` or `{"status":"busy"}`.

```bash
curl --fail-with-body --max-time 15 'https://deeptrail.io/api/v1/queue' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY"
```

This read-only request uses no investigation credits. The POST response determines whether your investigation was admitted.

## Create an investigation

Send `Content-Type: application/json` and a saved unique `Idempotency-Key`. The body accepts exactly:

| Field | Type | Meaning |
| --- | --- | --- |
| input | string | Nonblank raw text, up to 2,000 UTF-16 code units: a public profile URL, handle with platform, or name with context |
| depth | integer | Any integer 1–20, costing one credit per level |

Send related clues together in one input field, for example `@ada.vale.demo on Instagram` or `Ada Vale, designer at Fictional Studio`. The backend assesses the clue and may request context or report an unsupported source; do not silently select a person or platform. Do not send `mode` or `stream`: the API uses depth rather than website Flash/Deep. Depth controls effort, not certainty. Replace the fictional clue with your intended subject.

### cURL

```bash
curl --fail-with-body --max-time 30 --request POST 'https://deeptrail.io/api/v1/investigations' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header "Idempotency-Key: $DEEPTRAIL_IDEMPOTENCY_KEY" \
  --header 'Content-Type: application/json' \
  --data '{"input":"@ada.vale.demo on Instagram","depth":5}' \
  --output receipt.json
```

### Python (standard library)

```python
# Python 3 · run on your server
import json, os
from pathlib import Path
from urllib.request import Request, urlopen

request = Request("https://deeptrail.io/api/v1/investigations",
    data=json.dumps({"input": "@ada.vale.demo on Instagram", "depth": 5}).encode(),
    headers={
        "Authorization": "Bearer " + os.environ["DEEPTRAIL_API_KEY"],
        "Idempotency-Key": os.environ["DEEPTRAIL_IDEMPOTENCY_KEY"],
        "Content-Type": "application/json",
        "User-Agent": "DeepTrail-API-Client/1.0"
    }, method="POST")
with urlopen(request, timeout=30) as response:
    if response.status != 202:
        raise RuntimeError("Expected an admission receipt")
    Path("receipt.json").write_text(json.dumps(json.load(response)))
```

### JavaScript (Node.js 22+)

```javascript
// Node.js 22+ · run on your server
import { writeFile } from 'node:fs/promises';

const response = await fetch('https://deeptrail.io/api/v1/investigations', {
  method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000),
  headers: {
    Authorization: 'Bearer ' + process.env.DEEPTRAIL_API_KEY,
    'Idempotency-Key': process.env.DEEPTRAIL_IDEMPOTENCY_KEY,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({ input: '@ada.vale.demo on Instagram', depth: 5 })
});
if (response.status !== 202) throw new Error('HTTP ' + response.status);
await writeFile('receipt.json', JSON.stringify(await response.json()));
```

### Admission receipt

HTTP 202, with `Location` equal to `statusUrl`:

```json
{
  "data": {
    "investigationId": "case_0123456789abcdef",
    "depth": 5,
    "creditsCharged": 5,
    "statusUrl": "/api/v1/investigations/case_0123456789abcdef",
    "eventsUrl": "/api/v1/investigations/case_0123456789abcdef/events"
  }
}
```

Save the receipt before subscribing. Resolve relative URLs against the API origin and validate that they stay on the expected origin and investigation paths before sending credentials. A receipt acknowledges admission, not current status or completion.

If admission times out or its response is lost, repeat the identical body/key. A replay returns the same receipt and `Idempotency-Replayed: true`, with no second debit. Changed parameters return `409 idempotency_conflict`. Never invent another key to recover an uncertain admission. Once the ID is known, use GET to recover.

## Read status and results

```bash
curl 'https://deeptrail.io/api/v1/investigations/case_0123456789abcdef' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY"
```

Poll every few seconds with backoff and jitter. Honor `Retry-After` and stop on a terminal status. Reads consume shared read quota (currently 120/minute/account) but no investigation credits.

Pending status is queued or running, with result null:

```json
{
  "data": {
    "investigationId": "case_0123456789abcdef",
    "depth": 5,
    "creditsCharged": 5,
    "status": "running",
    "expiresAt": "2026-11-15T08:00:00Z",
    "result": null
  }
}
```

Completed returns a full Website 2.0 output. This fictional minimal example passes the frontend's complete result validation:

```json
{
  "data": {
    "investigationId": "case_0123456789abcdef",
    "depth": 5,
    "creditsCharged": 5,
    "status": "completed",
    "expiresAt": "2026-11-15T08:00:00Z",
    "result": {
      "schemaVersion": "2.0",
      "qualificationVersion": "example-qualification-v1",
      "investigation": {
        "id": "case_0123456789abcdef",
        "revision": 1,
        "projectionVersion": "example-projection-v1",
        "status": "completed",
        "createdAt": "2026-11-14T08:00:00Z",
        "updatedAt": "2026-11-14T08:08:00Z",
        "streamSequence": 2,
        "seed": {
          "platform": "instagram",
          "input": "@ada.vale.demo on Instagram",
          "normalizedHandle": "ada.vale.demo"
        },
        "subject": {
          "entityId": "account_example",
          "seedAccountEntityId": "account_example"
        },
        "completion": {
          "reason": "The research budget was reached; some questions remain unresolved.",
          "stopReason": "profile_budget",
          "openGapCount": 2,
          "deferredGapCount": 0
        },
        "completedAt": "2026-11-14T08:08:00Z"
      },
      "entities": [
        {
          "id": "account_example",
          "kind": "account",
          "label": "@ada.vale.demo",
          "account": {
            "platform": "instagram",
            "handle": "ada.vale.demo",
            "profileUrl": "https://www.instagram.com/ada.vale.demo/"
          },
          "evidence": []
        }
      ],
      "relationships": [],
      "activities": [],
      "claims": [],
      "sources": [],
      "evidence": [],
      "coverage": [],
      "warnings": []
    }
  }
}
```

Execution failure also returns HTTP 200. Check `data.status`, preserve partial findings when present, and distinguish job failure from a request/network error:

```json
{
  "data": {
    "investigationId": "case_0123456789abcdef",
    "depth": 5,
    "creditsCharged": 5,
    "status": "failed",
    "expiresAt": "2026-11-15T08:00:00Z",
    "result": null,
    "error": {
      "code": "runtime_error",
      "message": "The investigation could not be completed."
    }
  }
}
```

## Stream progress

```bash
curl --no-buffer 'https://deeptrail.io/api/v1/investigations/case_0123456789abcdef/events' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header 'Accept: text/event-stream'
```

Use fetch streaming or an SDK that can set Authorization and Last-Event-ID. Native browser EventSource cannot attach the custom Bearer header. SSE JSON uses a `data` envelope, independent of the website graph-mutation protocol.

```text
: keepalive

id: evt_accepted
event: processing
data: {"data":{"investigationId":"case_0123456789abcdef","status":"queued","message":"Investigation accepted. Waiting for an available worker."}}

id: evt_progress
event: processing
data: {"data":{"investigationId":"case_0123456789abcdef","status":"running","message":"Reviewing public sources and checking findings."}}
```

| Event | Envelope fields |
| --- | --- |
| processing | data: investigationId, status, message; initial metadata may include depth and creditsCharged |
| completed | data: investigationId, depth, creditsCharged, status completed, full result |
| error | data: investigationId, depth, creditsCharged, status failed, safe error; partial result when available |

Each event has an opaque stable ID. Deduplicate replayed IDs and remember the last fully received one. On EOF without a terminal event, check status and reconnect to the same GET URL with Last-Event-ID. Unknown IDs replay from the beginning. Streams currently rotate after about 120 seconds; comment heartbeats are transport activity rather than progress. Handle network or edge closures the same way. Closing a connection does not cancel a job.

Only events GET uses a subscriber slot. JSON `429 stream_limited` before SSE headers does not purchase or cancel work. Honor Retry-After or fall back to status polling. Reconnects consume read quota, not start quota or credits.

## Runnable recovery example

Download [deeptrail-api.mjs](https://deeptrail.io/docs/deeptrail-api.mjs), set DEEPTRAIL_API_KEY in the server environment, then run:

```bash
node deeptrail-api.mjs '@ada.vale.demo on Instagram' 5 investigation.json
# Polling only:
node deeptrail-api.mjs '@ada.vale.demo on Instagram' 5 investigation.json --poll
```

The example saves body/key before admission, saves the receipt, checks status around SSE reconnections, deduplicates progress, honors retry limits, and falls back on stream saturation. Rerun with the same arguments/state file to recover; use a new file only for an intended new purchase. Its files contain investigation data; keep them private. It validates transport and result structure; validate Website 2.0 records and evidence references before using findings in your application.

## Errors

| HTTP | Category | Recovery |
| --- | --- | --- |
| 400 / 422 | Check your input | Correct the request or add the context requested by the backend before submitting again. |
| 401 | Authentication | Use a valid, active API key. |
| 402 | Insufficient credits | Add credits, then submit your intended investigation. |
| 403 | Access denied | Check account restrictions. Use X-Request-ID when contacting support. |
| 404 | Not found | The investigation is unavailable to this account, unknown, or expired. |
| 409 | idempotency_conflict | Restore the original body for this key. Use a new key only for an intentional new investigation. |
| 410 | Expired replay | The retained result has expired. Replaying this purchase does not start another job. |
| 429 | Rate or stream limit | Honor Retry-After. For stream_limited, use status polling instead. |
| 5xx | Temporary service error | Back off. Retry admission with the same key/body, or recover a known job using GET. |

Pre-admission failures use normal HTTP status codes and an error object with code and safe message. Preserve X-Request-ID for diagnostics without logging secrets or investigation inputs. Execution failure is instead a terminal job status. Never interpret HTTP 200 alone as successful research.

## Results and media

Validate `data.result` against the [complete result JSON Schema](https://deeptrail.io/docs/investigation-output.schema.json). It defines record fields and enums; also enforce stable-ID references and preserve evidence qualifications. The schema applies to result objects, not receipts or the outer status/SSE envelope.

Website 2.0 returns investigation metadata plus entities, relationships, activities, claims, sources, evidence, coverage and warnings. Stable IDs connect records. Preserve observed/inferred qualification, confidence, source provenance and uncertainty. Completion can include warnings, unresolved gaps or a normal budget stop; it does not guarantee exhaustive discovery or identity certainty.

Use signed media links directly, without forwarding the DeepTrail Bearer header to storage. GET status again to refresh expired links while the result remains available. Save needed outputs before expiresAt; reads do not extend availability. Idempotency receipts are retained for seven days. Replaying an expired result returns 410 and does not create another purchase.

Another account's job, non-API job, unknown ID and expired ID all return the same 404. Account key rotation preserves ownership. Website investigation endpoints, events, authentication and Flash/Deep behavior are separate.

## Python SDK

Use Python 3.11 or later. Install from the checkout with `python -m pip install .`, or install with `python -m pip install deeptrail` once the first release is on PyPI. The client reads `DEEPTRAIL_API_KEY` from the environment unless you pass `api_key` explicitly.

```python
import os

from deeptrail import DeepTrail

client = DeepTrail()
print(client.check_queue())

# Save a unique key, the exact clue, and the depth before calling this method.
receipt = client.create_investigation(
    "@ada.vale.demo on Instagram", 5,
    idempotency_key=os.environ["DEEPTRAIL_IDEMPOTENCY_KEY"],
)
investigation_id = receipt["investigationId"]
print(client.get_investigation(investigation_id))
```

Save the receipt after submission. If admission is uncertain, retry the same clue, depth, and key. The create and status methods return the API's `data` object. An unsuccessful HTTP status raises `APIError`, with `status_code`, `code`, `retry_after`, and `request_id` available for recovery and support. Transport failures and invalid responses raise `DeepTrailError`. Job failure appears as `status: failed` in the status response and can include partial findings.

```python
with client.stream_events(investigation_id) as events:
    for event in events:
        print(event["id"], event["event"], event["data"]["status"])
        if event["event"] in {"completed", "error"}:
            break
```

`stream_events` opens one connection. If it closes before a terminal event, check status and resume with `last_event_id` from the last fully received event. Deduplicate IDs after reconnecting and honor `Retry-After` on rate limits.

## Command line

Set `DEEPTRAIL_API_KEY` in your shell, and save a unique `DEEPTRAIL_IDEMPOTENCY_KEY` for the intended submission.

```sh
deeptrail queue
deeptrail start '@ada.vale.demo on Instagram' --depth 5 --idempotency-key "$DEEPTRAIL_IDEMPOTENCY_KEY"
deeptrail status case_0123456789abcdef
deeptrail events case_0123456789abcdef --last-event-id evt_accepted
```

Replace the example investigation and event IDs with values from your own run. The CLI writes JSON to standard output. `events` writes one JSON object per line and exits with status 1 if the stream ends before a terminal event. After reading a terminal event, check its job status for success or failure.

## Local MCP server

Install from the checkout with `python -m pip install '.[mcp]'`, or use `python -m pip install 'deeptrail[mcp]'` once the package is on PyPI. Configure your MCP host as follows.

| Setting | Value |
| --- | --- |
| Transport | `stdio` |
| Command | Absolute path to the installed `deeptrail` executable |
| Arguments | `["mcp"]` |
| Environment or secret | `DEEPTRAIL_API_KEY` set to your dashboard API key |

Tool discovery works before the API key is configured. To check discovery, use [MCP Inspector](https://github.com/modelcontextprotocol/inspector).

```sh
npx @modelcontextprotocol/inspector --cli /absolute/path/to/deeptrail mcp --method tools/list
```

| Tool | Arguments | Result |
| --- | --- | --- |
| `check_queue` | None | Queue availability |
| `create_investigation` | `input`, integer `depth` from 1 to 20, saved `idempotency_key` | Admission receipt. The first admission costs one credit per level. |
| `get_investigation` | `investigation_id` from the receipt | Job status and available results, including evidence and qualifications |

Use the same `input`, `depth`, and saved `idempotency_key` to recover an uncertain submission. Poll `get_investigation` until the job reaches a terminal status, honoring rate limits.

## Publishing the package and MCP listing

Create a GitHub Actions environment named `pypi` in the organization repository. For the first release, add a pending GitHub Actions Trusted Publisher in your [PyPI account publishing settings](https://pypi.org/manage/account/publishing/). Use these values for the publisher.

| PyPI field | Value |
| --- | --- |
| PyPI project name | `deeptrail` |
| Owner | `deeptrailio` |
| Repository name | `deeptrail` |
| Workflow name | `publish.yml` |
| Environment name | `pypi` |

Keep the version in `pyproject.toml`, both version fields in `server.json`, and the manifest's `deeptrail[mcp]==…` requirement in sync. After committing, push a matching `v` tag (`v0.1.0` for the first release). The release workflow tests the installed wheel, uploads the wheel and source distribution to PyPI through Trusted Publishing, then publishes `io.github.deeptrailio/deeptrail` to the MCP Registry using GitHub Actions OIDC. If the MCP job fails after PyPI succeeds, rerun the failed job from the same tag. See the [PyPI setup guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) and [MCP Registry publishing guide](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/github-actions.mdx).
