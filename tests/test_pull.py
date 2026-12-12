import hashlib
import json

import pytest
from mcp import MCPError

from copium import constructor
from tests.fake_constructor import FakeConstructor
from tests.fixtures import block, record

RECORDS = [record(i) for i in range(1, 6)]


async def no_pause(seconds):
    no_pause.waits.append(seconds)


@pytest.fixture
def fake(monkeypatch):
    with FakeConstructor(RECORDS, page_size=2, token="invented-token") as server:
        monkeypatch.setenv("COPIUM_CONSTRUCTOR_URL", server.url)
        monkeypatch.setenv("COPIUM_CONSTRUCTOR_TOKEN", "invented-token")
        no_pause.waits = []
        yield server


def test_pull_pages_every_record_into_a_snapshot(fake, tmp_path):
    snapshot = constructor.pull(tmp_path, pause=no_pause)
    lines = (snapshot / "records.jsonl").read_text().splitlines()
    assert [json.loads(line) for line in lines] == RECORDS
    assert fake.calls == [{"cursor": 0, "limit": 20}, {"cursor": 2, "limit": 20}, {"cursor": 4, "limit": 20}]
    assert no_pause.waits == [1.0, 1.0]


def test_manifest_describes_the_snapshot(fake, tmp_path):
    snapshot = constructor.pull(tmp_path, pause=no_pause)
    manifest = json.loads((snapshot / "manifest.json").read_text())
    assert snapshot.parent == tmp_path / "snapshots"
    assert manifest["recordsSha256"] == hashlib.sha256((snapshot / "records.jsonl").read_bytes()).hexdigest()
    assert manifest["swipeCount"] == 5
    assert manifest["blockCount"] == 10
    assert manifest["listVersions"] == [{"block": 2, "swipe": 3}]
    assert manifest["constructorUrl"] == fake.url
    assert manifest["pulledAt"].endswith("+00:00")


def test_read_snapshot_returns_the_records_and_refuses_an_edited_file(fake, tmp_path):
    snapshot = constructor.pull(tmp_path, pause=no_pause)
    assert constructor.read_snapshot(snapshot) == RECORDS
    (snapshot / "records.jsonl").write_text("{}\n")
    with pytest.raises(ValueError):
        constructor.read_snapshot(snapshot)


def test_pull_fails_on_a_wrong_token(fake, tmp_path, monkeypatch):
    monkeypatch.setenv("COPIUM_CONSTRUCTOR_TOKEN", "wrong")
    with pytest.raises(BaseException):
        constructor.pull(tmp_path, pause=no_pause)
    assert not (tmp_path / "snapshots").exists()


def test_an_oversized_page_is_asked_again_with_half_the_limit(tmp_path, monkeypatch):
    records = [record(i) for i in range(1, 8)]
    records[5] = record(6, blocks=[block(6001, 0, words=450)])
    monkeypatch.setenv("COPIUM_CONSTRUCTOR_TOKEN", "invented-token")
    with FakeConstructor(records, page_size=100, token="invented-token") as server:
        monkeypatch.setenv("COPIUM_CONSTRUCTOR_URL", server.url)
        snapshot = constructor.pull(tmp_path, pause=no_pause, sse_event_limit=7000)
    assert constructor.read_snapshot(snapshot) == records
    assert [(c["cursor"], c["limit"]) for c in server.calls] == [
        (0, 20), (0, 10), (0, 5), (0, 2),
        (2, 20), (2, 10), (2, 5), (2, 2),
        (4, 20), (4, 10), (4, 5), (4, 2), (4, 1),
        (5, 20), (5, 10), (5, 5), (5, 2), (5, 1),
        (6, 20),
    ]


def test_a_single_record_over_the_limit_fails_the_pull(tmp_path, monkeypatch):
    monkeypatch.setenv("COPIUM_CONSTRUCTOR_TOKEN", "invented-token")
    with FakeConstructor([record(1, blocks=[block(1001, 0, words=450)])], page_size=100, token="invented-token") as server:
        monkeypatch.setenv("COPIUM_CONSTRUCTOR_URL", server.url)
        with pytest.raises(ExceptionGroup) as failure:
            constructor.pull(tmp_path, pause=no_pause, sse_event_limit=6000)
    assert failure.group_contains(MCPError, match="exceeded the 6000 byte limit", depth=None)
    assert [c["limit"] for c in server.calls] == [20, 10, 5, 2, 1]
    assert not (tmp_path / "snapshots").exists()
