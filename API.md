# DeepTrail API reference

Build evidence-backed online profile investigations into your application.

- Website documentation: [deeptrail.io/docs](https://deeptrail.io/docs)
- API origin: `https://deeptrail.io`
- Collection: `/api/v1/investigations`
- API keys: [Dashboard](https://deeptrail.io/dashboard)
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

POST admits a durable job immediately after admission commits, without waiting for research or acquiring a stream slot. Polling and streaming follow the same job. Disconnects never cancel or rerun it.

## Create an investigation

Send `Content-Type: application/json` and a saved unique `Idempotency-Key`. The body accepts exactly:

| Field | Type | Meaning |
| --- | --- | --- |
| input | string | A supported HTTPS person-profile URL |
| depth | integer | Any integer 1–20, costing one credit per level |

Do not send `mode` or `stream`. Website Flash/Deep and broader starting-point intake remain separate. Depth controls effort, not certainty. Replace the example URL with your intended public profile.

### cURL

```bash
# Save this body and key before submitting. Reuse both on retry.
curl --request POST 'https://deeptrail.io/api/v1/investigations' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header 'Content-Type: application/json' \
  --header 'Idempotency-Key: my-investigation-001' \
  --data '{"input":"https://x.com/example","depth":5}'
```

### Python (standard library)

```python
# Python 3 · standard library · run on your server
import json, os, uuid
from pathlib import Path
from urllib.request import Request, urlopen

draft = Path("investigation-request.json")
if not draft.exists():
    with draft.open("x") as file:
        json.dump({
            "key": str(uuid.uuid4()),
            "body": {"input": "https://x.com/example", "depth": 5}
        }, file)
saved = json.loads(draft.read_text())
request = Request(
    "https://deeptrail.io/api/v1/investigations",
    data=json.dumps(saved["body"]).encode(),
    headers={
        "Authorization": "Bearer " + os.environ["DEEPTRAIL_API_KEY"],
        "Content-Type": "application/json",
        "Idempotency-Key": saved["key"]
    }, method="POST"
)
with urlopen(request, timeout=30) as response:
    if response.status != 202:
        raise RuntimeError("Expected a 202 admission receipt")
    receipt = json.load(response)
Path("investigation-receipt.json").write_text(json.dumps(receipt))
```

### JavaScript (Node.js 22+)

```javascript
// Node.js 22+ · run on your server
import { readFile, writeFile } from 'node:fs/promises';
import { randomUUID } from 'node:crypto';

const draftPath = 'investigation-request.json';
let saved;
try {
  saved = JSON.parse(await readFile(draftPath, 'utf8'));
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
  saved = { key: randomUUID(),
    body: { input: 'https://x.com/example', depth: 5 } };
  await writeFile(draftPath, JSON.stringify(saved), { flag: 'wx' });
}
const response = await fetch(
  'https://deeptrail.io/api/v1/investigations', {
    method: 'POST', redirect: 'error',
    signal: AbortSignal.timeout(30_000),
    headers: {
      Authorization: 'Bearer ' + process.env.DEEPTRAIL_API_KEY,
      'Content-Type': 'application/json',
      'Idempotency-Key': saved.key
    },
    body: JSON.stringify(saved.body)
  });
if (response.status !== 202)
  throw new Error('Admission failed: HTTP ' + response.status);
const receipt = await response.json();
await writeFile('investigation-receipt.json', JSON.stringify(receipt));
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
          "platform": "x",
          "input": "https://x.com/example",
          "normalizedHandle": "example"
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
          "label": "@example",
          "account": {
            "platform": "x",
            "handle": "example",
            "profileUrl": "https://x.com/example"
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
curl --no-buffer \
  'https://deeptrail.io/api/v1/investigations/case_0123456789abcdef/events' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header 'Accept: text/event-stream'

# On reconnect, add:
# --header 'Last-Event-ID: <last received event ID>'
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
node deeptrail-api.mjs 'https://x.com/example' 5 investigation.json
# Polling only:
node deeptrail-api.mjs 'https://x.com/example' 5 investigation.json --poll
```

The example saves body/key before admission, saves the receipt, checks status around SSE reconnections, deduplicates progress, honors retry limits, and falls back on stream saturation. Rerun with the same arguments/state file to recover; use a new file only for an intended new purchase. Its files contain investigation data; keep them private. It validates transport and result structure; validate Website 2.0 records and evidence references before using findings in your application.

## Errors

| HTTP | Category | Recovery |
| --- | --- | --- |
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

Website 2.0 returns investigation metadata plus entities, relationships, activities, claims, sources, evidence, coverage and warnings. Stable IDs connect records. Preserve observed/inferred qualification, confidence, source provenance and uncertainty. Completion can include warnings, unresolved gaps or a normal budget stop; it does not guarantee exhaustive discovery or identity certainty.

Use signed media links directly, without forwarding the DeepTrail Bearer header to storage. GET status again to refresh expired links while the result remains available. Save needed outputs before expiresAt; reads do not extend availability. Idempotency receipts are retained for seven days. Replaying an expired result returns 410 and does not create another purchase.

Another account's job, non-API job, unknown ID and expired ID all return the same 404. Account key rotation preserves ownership. Website investigation endpoints, events, authentication and Flash/Deep behavior are separate.
