import hashlib
import json
from pathlib import Path

from copium.filters import QUALITY_REASONS, drop_reason

SIZE = 20
PER_SCORE = 4
SCORES = range(1, 6)
MIN_RHO = 0.6


def copy_strength(record):
    score = record["tags"].get("copy_strength")
    return score if isinstance(score, int) and 0 <= score <= 5 else None


def scored_sales_swipes(records):
    return [r for r in records if r["format"] == "sales_page" and copy_strength(r) is not None]


def calibration_hash(record):
    return hashlib.sha256(f"copium-calibrate-v1:{record['versionId']}".encode()).hexdigest()


def calibration_set(records):
    clean = [r for r in scored_sales_swipes(records) if not r["flags"] and all(drop_reason(r, b) not in QUALITY_REASONS for b in r["blocks"])]
    left = sorted(clean, key=calibration_hash)
    chosen = {}
    for score in SCORES:
        chosen[score] = [r for r in left if copy_strength(r) == score][:PER_SCORE]
        left = [r for r in left if r not in chosen[score]]
    for score in SCORES:
        while len(chosen[score]) < PER_SCORE and left:
            nearest = min(left, key=lambda r: (abs(copy_strength(r) - score), calibration_hash(r)))
            chosen[score].append(nearest)
            left.remove(nearest)
    return sorted((r for picked in chosen.values() for r in picked), key=calibration_hash)


def calibration_path(data_dir, snapshot):
    return Path(data_dir) / "calibration" / f"{Path(snapshot).name}.jsonl"


def write_calibration(path, records, constructor_url):
    site = constructor_url.removesuffix("/mcp")
    rows = [{"versionId": r["versionId"], "swipeId": r["swipeId"], "url": f"{site}/swipes/{r['swipeId']}", "rank": None} for r in calibration_set(records)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return rows


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        for i in order[start : end + 1]:
            result[i] = (start + end) / 2 + 1
        start = end + 1
    return result


def spearman(xs, ys):
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    spread = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return cov / spread


def market_rho(records):
    both = [r for r in scored_sales_swipes(records) if isinstance(r["tags"].get("ad_run_days"), (int, float))]
    if len(both) < 2:
        return None
    return spearman([r["tags"]["ad_run_days"] for r in both], [copy_strength(r) for r in both])


def agreement(path, records):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if any(row["rank"] is None for row in rows):
        return None, market_rho(records)
    scores = {r["versionId"]: copy_strength(r) for r in records}
    return spearman([-row["rank"] for row in rows], [scores[row["versionId"]] for row in rows]), market_rho(records)


def passing_rho(path, records):
    if not path.exists():
        raise SystemExit(f"--min-score needs a ranked calibration file, and {path} does not exist: run copium calibrate first")
    rho, _ = agreement(path, records)
    if rho is None:
        raise SystemExit(f"--min-score needs every rank filled in {path}")
    if rho < MIN_RHO:
        raise SystemExit(f"--min-score needs Spearman rho >= {MIN_RHO}, and {path} gives {rho:.2f}")
    return rho
