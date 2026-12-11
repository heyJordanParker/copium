import argparse

import sys

from copium import constructor, plan


def run_pull(args):
    print(constructor.pull(args.data))


def run_plan(args):
    records = constructor.read_snapshot(args.snapshot)
    planned, failures = plan.plan(records, args.data, limit=args.limit, fmt=args.format)
    print(f"planned {planned} sections, {len(failures)} failed")
    if failures:
        sys.exit(1)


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
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)
