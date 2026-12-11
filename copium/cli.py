import argparse

import sys

from copium import build, constructor, drafts, plan


def run_pull(args):
    print(constructor.pull(args.data))


def run_plan(args):
    records = constructor.read_snapshot(args.snapshot)
    planned, failures = plan.plan(records, args.data, limit=args.limit, fmt=args.format)
    print(f"planned {planned} sections, {len(failures)} failed")
    if failures:
        sys.exit(1)


def run_build(args):
    records = constructor.read_snapshot(args.snapshot)
    dataset, counts = build.build(args.snapshot, records, args.data, args.name, args.planner_model)
    print(f"{dataset}: {counts['train']} train, {counts['held_out']} held_out, {counts['unplanned']} skipped without a plan")


def run_drafts(args):
    written = drafts.drafts(args.data, args.name, drafts.adapter_writer(args.adapter, args.max_new_tokens), args.limit)
    print(f"drafted {written['train']} train, {written['held_out']} held_out")


def parser():
    root = argparse.ArgumentParser(prog="copium")
    root.add_argument("--data", default="data", help="data folder, default ./data")
    commands = root.add_subparsers(dest="command", required=True)
    pull = commands.add_parser("pull", help="page constructor's dataset.records into a new snapshot")
    pull.set_defaults(func=run_pull)
    plan_command = commands.add_parser("plan", help="reverse-plan each eligible section of a snapshot into data/plans.jsonl")
    plan_command.add_argument("snapshot")
    plan_command.add_argument("--limit", type=int, help="plan at most N new sections")
    plan_command.add_argument("--format", help="plan only swipes of this format")
    plan_command.set_defaults(func=run_plan)
    build_command = commands.add_parser("build", help="build the SFT dataset from a snapshot and data/plans.jsonl")
    build_command.add_argument("snapshot")
    build_command.add_argument("--name", required=True)
    build_command.add_argument("--planner-model", help="use only this planner model's plans, default $COPIUM_PLANNER_MODEL")
    build_command.set_defaults(func=run_build)
    drafts_command = commands.add_parser("drafts", help="draft each SFT example with the SFT adapter into DPO pairs")
    drafts_command.add_argument("name", help="dataset name under data/datasets")
    drafts_command.add_argument("--adapter", required=True, help="the SFT adapter folder run_sft.py saved")
    drafts_command.add_argument("--limit", type=int, help="draft at most N new examples per split")
    drafts_command.add_argument("--max-new-tokens", type=int, default=drafts.MAX_NEW_TOKENS)
    drafts_command.set_defaults(func=run_drafts)
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)
