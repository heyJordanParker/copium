import argparse


def parser():
    root = argparse.ArgumentParser(prog="copium")
    root.add_subparsers(dest="command", required=True)
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)
