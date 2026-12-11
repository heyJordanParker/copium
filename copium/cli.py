import argparse

from copium import constructor


def run_pull(args):
    print(constructor.pull(args.data))


def parser():
    root = argparse.ArgumentParser(prog="copium")
    root.add_argument("--data", default="data", help="data folder, default ./data")
    commands = root.add_subparsers(dest="command", required=True)
    pull = commands.add_parser("pull", help="page constructor's dataset.records into a new snapshot")
    pull.set_defaults(func=run_pull)
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)
