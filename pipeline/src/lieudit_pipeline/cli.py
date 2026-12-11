import argparse
import sys
from collections.abc import Sequence
from importlib.metadata import version

COMMANDS = {
    "fetch": "download the sources",
    "build": "build the places and the facts",
    "write": "run one step of the writing of a district",
    "review": "prepare the human review or record a verdict",
    "export": "publish a reviewed district",
    "stats": "report the state of the places and the stories",
    "eval": "compare prompt versions on the evaluation set",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lieudit",
        description="Build the places, the facts and the stories of Lieu-dit.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('lieudit-pipeline')}"
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    for name, summary in COMMANDS.items():
        subparsers.add_parser(name, help=summary, description=summary.capitalize() + ".")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    print(f"lieudit {arguments.command}: not implemented yet", file=sys.stderr)
    return 1
