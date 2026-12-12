import json
from datetime import datetime, timezone

import pytest

from copium.calibrate import calibration_set, spearman
from copium.cli import main
from copium.constructor import write_snapshot
from tests.fixtures import block, record, sentence


def scored(swipe_id, score, **tags):
    swipe = record(swipe_id)
    return {**swipe, "tags": {**swipe["tags"], "copy_strength": score, **tags}}


def library():
    return [scored(i, i % 6) for i in range(1, 61)] + [record(99)]


def test_the_calibration_set_is_stable_and_spans_the_scores():
    records = library()
    chosen = calibration_set(records)
    assert len(chosen) == 20
    assert [r["versionId"] for r in calibration_set(list(reversed(records)))] == [r["versionId"] for r in chosen]
    assert sorted(r["tags"]["copy_strength"] for r in chosen) == [1] * 4 + [2] * 4 + [3] * 4 + [4] * 4 + [5] * 4


def test_a_thin_score_fills_from_the_nearest_score():
    records = [scored(i, 1) for i in range(1, 3)] + [scored(i, 0) for i in range(3, 9)] + [scored(i, s) for s in range(2, 6) for i in range(s * 100, s * 100 + 4)]
    counts = [r["tags"]["copy_strength"] for r in calibration_set(records)]
    assert sorted(counts) == [0, 0, 1, 1] + [2] * 4 + [3] * 4 + [4] * 4 + [5] * 4


def test_the_calibration_set_keeps_a_short_headline_and_leaves_out_quality_drops_and_flags():
    short = {**scored(7, 3), "blocks": [block(7001, 0), block(7002, 1, words=5)]}
    noisy = {**scored(8, 3), "blocks": [block(8001, 0), {**block(8002, 1), "text": f"{sentence(24)}\n| guide the otters home."}]}
    flagged = {**scored(9, 3), "flags": ["duplicate"]}
    assert [r["swipeId"] for r in calibration_set([short, noisy, flagged])] == [7]


def test_spearman_averages_tied_ranks():
    assert spearman([1, 2, 3, 4, 5], [1, 2, 2, 4, 5]) == pytest.approx(0.9746794344808963)
    assert spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)


def snapshot_of(tmp_path, records):
    return write_snapshot(tmp_path, records, "https://swipes.example.test/mcp", datetime(2026, 12, 11, tzinfo=timezone.utc))


def test_calibrate_writes_a_blind_file_then_reports_both_agreements(tmp_path, capsys):
    snapshot = snapshot_of(tmp_path, library())
    main(["--data", str(tmp_path), "calibrate", snapshot.name])
    path = tmp_path / "calibration" / f"{snapshot.name}.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == 20
    assert {tuple(row) for row in rows} == {("versionId", "swipeId", "url", "rank")}
    assert rows[0]["url"] == f"https://swipes.example.test/swipes/{rows[0]['swipeId']}"
    assert "copy_strength" not in path.read_text()
    scores = {r["versionId"]: r["tags"]["copy_strength"] for r in library()[:-1]}
    by_strength = sorted(rows, key=lambda row: -scores[row["versionId"]])
    path.write_text("".join(json.dumps({**row, "rank": by_strength.index(row) + 1}) + "\n" for row in rows))
    capsys.readouterr()
    main(["--data", str(tmp_path), "calibrate", snapshot.name])
    out = capsys.readouterr().out
    assert "Spearman rho 0.98, passes the 0.6 bar" in out
    assert "ad_run_days vs copy_strength: no swipe has both" in out


def test_calibrate_refuses_a_snapshot_without_scores(tmp_path):
    snapshot = snapshot_of(tmp_path, [record(1)])
    with pytest.raises(SystemExit) as exit:
        main(["--data", str(tmp_path), "calibrate", snapshot.name])
    assert "no sales swipe" in str(exit.value.code) and "tags.copy_strength" in str(exit.value.code)
