import argparse
import json
import sys
from pathlib import Path

from copium import build, calibrate, constructor, drafts, plan, review


def run_pull(args):
    print(constructor.pull(args.data))


def run_plan(args):
    records = constructor.read_snapshot(args.snapshot)
    planned, failures = plan.plan(records, args.data, limit=args.limit, fmt=args.format, swipes=args.swipes and plan.read_swipes(args.swipes))
    print(f"planned {planned} pages, {len(failures)} failed")
    if failures:
        sys.exit(1)


def run_build(args):
    records = constructor.read_snapshot(args.snapshot)
    dataset, counts = build.build(args.snapshot, records, args.data, args.name, args.format, args.planner_model, args.min_score, args.swipes)
    print(f"{dataset}: {counts['train']} train and {counts['held_out']} held_out pages from {counts['sections']} sections, {sum(counts['dropped'].values())} sections dropped, see dataset.json")


def run_calibrate(args):
    snapshot = Path(args.data) / "snapshots" / Path(args.snapshot).name
    records = constructor.read_snapshot(snapshot)
    if not calibrate.scored_sales_swipes(records):
        sys.exit(f"no sales swipe in {snapshot} carries tags.copy_strength")
    path = calibrate.calibration_path(args.data, snapshot)
    if not path.exists():
        rows = calibrate.write_calibration(path, records, json.loads((snapshot / "manifest.json").read_text())["constructorUrl"])
        print(f"wrote {len(rows)} swipes to {path}: fill each rank from 1 (strongest) to {len(rows)}, with no ties, then run copium calibrate again")
        return
    rho, market = calibrate.agreement(path, records)
    if rho is None:
        sys.exit(f"{path} has empty ranks: fill each rank from 1 (strongest), with no ties")
    print(f"Jordan's ranking vs copy_strength: Spearman rho {rho:.2f}, {'passes' if rho >= calibrate.MIN_RHO else 'misses'} the {calibrate.MIN_RHO} bar")
    print("ad_run_days vs copy_strength: " + ("no swipe has both" if market is None else f"Spearman rho {market:.2f}"))


def run_drafts(args):
    splits = (args.split,) if args.split else build.SPLITS
    written = drafts.drafts(args.data, args.name, drafts.adapter_writer(args.adapter, args.max_new_tokens, args.batch_size), args.adapter, args.limit, splits)
    print("drafted " + ", ".join(f"{count} {side}" for side, count in written.items()))


def run_review(args):
    dataset = Path(args.data) / "datasets" / args.name
    if args.report:
        print(review.report_line(review.report(dataset, args.adapter)))
    else:
        review.serve(dataset, args.adapter, args.port)


def parser():
    root = argparse.ArgumentParser(prog="copium")
    root.add_argument("--data", default="data", help="data folder, default ./data")
    commands = root.add_subparsers(dest="command", required=True)
    pull = commands.add_parser("pull", help="page constructor's dataset.records into a new snapshot")
    pull.set_defaults(func=run_pull)
    plan_command = commands.add_parser("plan", help="reverse-plan each page of a snapshot into data/plans.jsonl, one planner call per page")
    plan_command.add_argument("snapshot")
    plan_command.add_argument("--limit", type=int, help="plan at most N new pages")
    plan_command.add_argument("--format", help="plan only swipes of this format")
    plan_command.add_argument("--swipes", help="plan only the swipes in this JSON list of swipe ids")
    plan_command.set_defaults(func=run_plan)
    build_command = commands.add_parser("build", help="build the SFT dataset from a snapshot and data/plans.jsonl")
    build_command.add_argument("snapshot")
    build_command.add_argument("--name", required=True)
    build_command.add_argument("--format", action="append", required=True, help="build from swipes of this format; repeat for more")
    build_command.add_argument("--planner-model", help="use only this planner model's plans, default $COPIUM_PLANNER_MODEL")
    build_command.add_argument("--min-score", type=int, help="keep in train only sales swipes whose tags.copy_strength is at least N; needs a passing calibration")
    build_command.add_argument("--swipes", help="build only from the swipes in this JSON list of swipe ids; the rest drop as not_in_swipes")
    build_command.set_defaults(func=run_build)
    calibrate_command = commands.add_parser("calibrate", help="write 20 sales swipes for Jordan to rank blind, then report how copy_strength agrees")
    calibrate_command.add_argument("snapshot", help="snapshot name or folder under data/snapshots")
    calibrate_command.set_defaults(func=run_calibrate)
    drafts_command = commands.add_parser("drafts", help="draft each SFT example with the SFT adapter into DPO pairs")
    drafts_command.add_argument("name", help="dataset name under data/datasets")
    drafts_command.add_argument("--adapter", required=True, help="the SFT adapter folder run_sft.py saved")
    drafts_command.add_argument("--limit", type=int, help="draft at most N new examples per split")
    drafts_command.add_argument("--split", choices=build.SPLITS, help="draft only this split")
    drafts_command.add_argument("--batch-size", type=int, default=drafts.BATCH_SIZE)
    drafts_command.add_argument("--max-new-tokens", type=int, default=drafts.MAX_NEW_TOKENS)
    drafts_command.set_defaults(func=run_drafts)
    review_command = commands.add_parser("review", help="serve a page to score each held-out page's draft against the original into reviews.jsonl")
    review_command.add_argument("name", help="dataset name under data/datasets")
    review_command.add_argument("--port", type=int, default=8000)
    review_command.add_argument("--adapter", required=True, help="the adapter whose drafts and answers the page shows")
    review_command.add_argument("--report", action="store_true", help="print the round's report instead of serving the page")
    review_command.set_defaults(func=run_review)
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)
