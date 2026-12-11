import hashlib
import json

import pytest

from copium import constructor
from tests.fake_constructor import FakeConstructor
from tests.fixtures import record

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
    assert fake.calls == [{"cursor": None, "limit": 100}, {"cursor": 2, "limit": 100}, {"cursor": 4, "limit": 100}]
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
