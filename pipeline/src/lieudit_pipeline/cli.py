import argparse
import logging
import sys
from collections.abc import Sequence
from importlib.metadata import version

from lieudit_pipeline import config
from lieudit_pipeline.fetch import create_client, fetch_sources
from lieudit_pipeline.sources import ADAPTERS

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
    commands = {
        name: subparsers.add_parser(name, help=summary, description=summary.capitalize() + ".")
        for name, summary in COMMANDS.items()
    }
    commands["fetch"].add_argument(
        "--source", choices=ADAPTERS, metavar="ID", help=f"only this source: {', '.join(ADAPTERS)}"
    )
    return parser


def run_fetch(source: str | None) -> int:
    adapters = [ADAPTERS[source]] if source else list(ADAPTERS.values())
    with create_client() as client:
        failed = fetch_sources(adapters, client, config.RAW_DIRECTORY)
    if failed:
        print(f"lieudit fetch: failed for {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    if arguments.command == "fetch":
        return run_fetch(arguments.source)
    print(f"lieudit {arguments.command}: not implemented yet", file=sys.stderr)
    return 1
