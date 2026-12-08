import json
import unittest
from unittest.mock import patch

import httpx

from deeptrail import APIError, DeepTrail, DeepTrailError


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.responses = []

        def handle(request):
            self.requests.append(request)
            return self.responses.pop(0)

        http = httpx.Client(transport=httpx.MockTransport(handle))
        self.addCleanup(http.close)
        stream = patch("httpx.stream", http.stream)
        stream.start()
        self.addCleanup(stream.stop)
        self.client = DeepTrail(api_key="fixture-key")

    def test_submission_replays_exact_request_and_reads_job(self):
        receipt = {"investigationId": "case_fixture", "depth": 20, "creditsCharged": 20}
        failed = {"investigationId": "case_fixture", "status": "failed", "result": {"evidence": []}}
        self.responses.extend([
            httpx.Response(202, json={"data": receipt}),
            httpx.Response(202, json={"data": receipt}, headers={"Idempotency-Replayed": "true"}),
            httpx.Response(200, json={"data": failed}),
        ])
        clue = " " + "😀" * 999 + " "
        for _ in range(2):
            self.assertEqual(self.client.create_investigation(clue, 20, idempotency_key="saved-key"), receipt)
        self.assertEqual(self.client.get_investigation(receipt["investigationId"]), failed)

        for request in self.requests[:2]:
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url), "https://deeptrail.io/api/v1/investigations")
            self.assertEqual(request.headers["Idempotency-Key"], "saved-key")
            self.assertEqual(request.headers["Authorization"], "Bearer fixture-key")
            self.assertEqual(json.loads(request.content), {"input": clue, "depth": 20})
        self.assertEqual(self.requests[0].content, self.requests[1].content)
        self.assertEqual(self.requests[2].method, "GET")
        self.assertEqual(self.requests[2].url.path, "/api/v1/investigations/case_fixture")

    def test_rejects_invalid_input_before_admission(self):
        for clue, depth, key in [
            (" ", 1, "key"), ("😀" * 1001, 1, "key"), ("clue", 21, "key"),
            ("clue", True, "key"), ("clue", 1, ""), ("clue", 1, "invalid\r\nheader"),
        ]:
            with self.subTest(clue=clue[:10], depth=depth, key=key), self.assertRaises(ValueError):
                self.client.create_investigation(clue, depth, idempotency_key=key)
        with self.assertRaises(ValueError):
            self.client.get_investigation("https://example.test/another-origin")
        self.assertEqual(self.requests, [])

    def test_rate_limit_metadata_and_no_redirects(self):
        self.responses.extend([
            httpx.Response(429, headers={"Retry-After": "12", "X-Request-ID": "req_fixture"},
                           json={"error": {"code": "stream_limited", "message": "fixture-key"}}),
            httpx.Response(302, headers={"Location": "https://example.test/another-origin"}),
        ])
        with self.assertRaises(APIError) as caught, self.client.stream_events("case_fixture"):
            self.fail("Expected a stream limit response")
        error = caught.exception
        self.assertEqual((error.status_code, error.code, error.retry_after, error.request_id),
                         (429, "stream_limited", "12", "req_fixture"))
        self.assertNotIn("fixture-key", str(error))
        with self.assertRaises(APIError) as caught:
            self.client.check_queue()
        self.assertEqual(caught.exception.status_code, 302)
        self.assertEqual(self.requests[-1].url.host, "deeptrail.io")
        self.assertEqual(len(self.requests), 2)

    def test_stream_resumes_and_emits_only_complete_events(self):
        self.responses.append(httpx.Response(
            200, headers={"Content-Type": "text/event-stream; charset=utf-8"},
            content=(
                '\ufeff: keepalive\r\n\r\n'
                'id: evt_progress\r\nevent: processing\r\n'
                'data: {"data": {\r\ndata: "status": "running"}}\r\n\r\n'
                'event: completed\r\ndata: {"data": {"status": "completed"}}\r\n'
            ).encode(),
        ))
        with self.client.stream_events("case_fixture", last_event_id="evt_accepted") as events:
            self.assertEqual(list(events), [
                {"id": "evt_progress", "event": "processing", "data": {"status": "running"}},
            ])
        self.assertEqual(self.requests[0].url.path, "/api/v1/investigations/case_fixture/events")
        self.assertEqual(self.requests[0].headers["Last-Event-ID"], "evt_accepted")
        self.assertEqual(self.requests[0].headers["Accept"], "text/event-stream")

    def test_stream_rejects_non_event_response(self):
        self.responses.append(httpx.Response(200, json={"data": {}}))
        with self.assertRaises(DeepTrailError), self.client.stream_events("case_fixture"):
            self.fail("Expected an invalid stream response")
