import asyncio
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession, MCPError
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

DEFAULT_URL = "https://swipes.parkerlabs.co/mcp"
PAGE_SIZE = 20
SSE_EVENT_LIMIT = 1048576
PAGE_PAUSE_SECONDS = 1.0


def tool_answer(result):
    if result.is_error:
        raise RuntimeError(f"dataset.records failed: {result.content}")
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


def is_oversized(error):
    return "Server-sent event exceeded" in str(error)


async def fetch_page(session, cursor):
    limit = PAGE_SIZE
    while True:
        arguments = {"limit": limit} if cursor is None else {"cursor": cursor, "limit": limit}
        try:
            return tool_answer(await session.call_tool("dataset.records", arguments))
        except MCPError as error:
            if not is_oversized(error) or limit == 1:
                raise
            limit = max(1, limit // 2)


async def fetch_records(url, token, pause=asyncio.sleep, sse_event_limit=SSE_EVENT_LIMIT):
    headers = {"Authorization": f"Bearer {token}"}
    records = []
    async with create_mcp_http_client(headers=headers) as http:
        async with streamable_http_client(url, http_client=http, max_sse_event_size=sse_event_limit) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                cursor = None
                while True:
                    page = await fetch_page(session, cursor)
                    records.extend(page["records"])
                    cursor = page["nextCursor"]
                    if cursor is None:
                        return records
                    await pause(PAGE_PAUSE_SECONDS)


def distinct_list_versions(records):
    seen = {json.dumps(r["listVersions"], sort_keys=True) for r in records}
    return [json.loads(v) for v in sorted(seen)]


def write_snapshot(data_dir, records, url, pulled_at):
    name = pulled_at.strftime("%Y-%m-%dT%H%M%SZ")
    snapshots = Path(data_dir) / "snapshots"
    target = snapshots / name
    staging = snapshots / f".{name}.partial"
    staging.mkdir(parents=True)
    body = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records).encode()
    (staging / "records.jsonl").write_bytes(body)
    manifest = {
        "recordsSha256": hashlib.sha256(body).hexdigest(),
        "recordCount": len(records),
        "swipeCount": len({r["swipeId"] for r in records}),
        "blockCount": sum(len(r["blocks"]) for r in records),
        "listVersions": distinct_list_versions(records),
        "constructorUrl": url,
        "pulledAt": pulled_at.isoformat(),
    }
    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    staging.rename(target)
    return target


def pull(data_dir, pause=asyncio.sleep, sse_event_limit=SSE_EVENT_LIMIT):
    url = os.environ.get("COPIUM_CONSTRUCTOR_URL", DEFAULT_URL)
    token = os.environ["COPIUM_CONSTRUCTOR_TOKEN"]
    records = asyncio.run(fetch_records(url, token, pause, sse_event_limit))
    return write_snapshot(data_dir, records, url, datetime.now(timezone.utc))


def read_snapshot(snapshot):
    snapshot = Path(snapshot)
    body = (snapshot / "records.jsonl").read_bytes()
    manifest = json.loads((snapshot / "manifest.json").read_text())
    if hashlib.sha256(body).hexdigest() != manifest["recordsSha256"]:
        raise ValueError(f"{snapshot} does not match its manifest")
    return [json.loads(line) for line in body.decode().splitlines()]
