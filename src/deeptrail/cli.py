"""Command-line access to the DeepTrail API and stdio MCP server."""

import argparse
from importlib.metadata import version
import json
import sys

from .client import DeepTrail, DeepTrailError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="deeptrail", description="Use the DeepTrail investigation API.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('deeptrail')}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("queue", help="Check queue availability.")
    start = commands.add_parser("start", help="Submit an investigation and print the admission receipt.")
    start.add_argument("input", help="Public profile URL, handle and platform, or name with context.")
    start.add_argument("--depth", required=True, type=int, help="1–20, at one credit per level.")
    start.add_argument("--idempotency-key", required=True, help="Saved key to reuse with this exact request.")
    status = commands.add_parser("status", help="Read a job's status and result.")
    status.add_argument("investigation_id", help="Investigation ID from the admission receipt.")
    events = commands.add_parser("events", help="Read one progress stream as newline-delimited JSON.")
    events.add_argument("investigation_id", help="Investigation ID from the admission receipt.")
    events.add_argument("--last-event-id", help="Resume after a previously received event.")
    commands.add_parser("mcp", help="Run the local MCP server over stdio.")
    args = parser.parse_args(argv)

    try:
        if args.command == "mcp":
            try:
                from .mcp_server import run
            except ModuleNotFoundError as exc:
                if exc.name != "mcp":
                    raise
                parser.error("Install the MCP extra with python -m pip install 'deeptrail[mcp]'.")
            run()
            return 0

        client = DeepTrail()
        if args.command == "events":
            with client.stream_events(args.investigation_id, last_event_id=args.last_event_id) as stream:
                for event in stream:
                    print(json.dumps(event), flush=True)
                    if event["event"] in ("completed", "error"):
                        return 0
            print("deeptrail: Stream ended. Check status and resume with the last event ID.", file=sys.stderr)
            return 1

        if args.command == "queue":
            result = client.check_queue()
        elif args.command == "start":
            result = client.create_investigation(args.input, args.depth, idempotency_key=args.idempotency_key)
        else:
            result = client.get_investigation(args.investigation_id)
        print(json.dumps(result, indent=2), flush=True)
    except ValueError as exc:
        parser.error(str(exc))
    except DeepTrailError as exc:
        print(f"deeptrail: {exc}", file=sys.stderr)
        if args.command == "start":
            print("deeptrail: If admission is uncertain, retry with the same input, depth, and key.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0
