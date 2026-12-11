import argparse
import logging
import math
import sys
from collections import Counter
from collections.abc import Sequence
from importlib.metadata import version

from lieudit_pipeline import config
from lieudit_pipeline.build.normalize import Origin
from lieudit_pipeline.build.places import BuildResult, SourceData, build_places
from lieudit_pipeline.db import open_database, save_build
from lieudit_pipeline.exclusions import read_excluded_places
from lieudit_pipeline.fetch import create_client, fetch_sources, read_manifest
from lieudit_pipeline.llm.run import (
    advance,
    describe_batch,
    limit_places,
    open_run,
    remaining_stories,
    stale_inputs,
    start_run,
)
from lieudit_pipeline.models import Language, PlaceKind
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


DISTRICTS = [f"paris-{number:02d}" for number in range(1, 21)]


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
    write = commands["write"]
    write.add_argument(
        "--district", required=True, choices=DISTRICTS, metavar="ID", help="paris-01 to paris-20"
    )
    write.add_argument("--lang", choices=[*Language, "both"], default="both")
    write.add_argument(
        "--limit", type=positive_integer, metavar="N", help="only N places, for a trial"
    )
    write.add_argument(
        "--dry-run", action="store_true", help="say what is left to do, and change nothing"
    )
    return parser


def positive_integer(text: str) -> int:
    if not text.isdecimal() or int(text) == 0:
        raise argparse.ArgumentTypeError(f"not a positive number: {text}")
    return int(text)


def run_fetch(source: str | None) -> int:
    adapters = [ADAPTERS[source]] if source else list(ADAPTERS.values())
    with create_client() as client:
        failed = fetch_sources(adapters, client, config.RAW_DIRECTORY)
    if failed:
        print(f"lieudit fetch: failed for {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def run_build() -> int:
    manifest = read_manifest(config.RAW_DIRECTORY)
    if missing := [source_id for source_id in ADAPTERS if source_id not in manifest]:
        print(f"lieudit build: run lieudit fetch first for {', '.join(missing)}", file=sys.stderr)
        return 1
    sources = {
        source_id: SourceData(
            origin=Origin(adapter.source, manifest[source_id].retrieved_at),
            records=list(adapter.records(manifest[source_id].directory(config.RAW_DIRECTORY))),
        )
        for source_id, adapter in ADAPTERS.items()
    }
    result = build_places(sources, read_excluded_places(config.EXCLUSIONS_PATH))
    with open_database(config.DATABASE_PATH) as connection:
        records = (record for data in sources.values() for record in data.records)
        save_build(connection, records, result)
    print(describe_build(result))
    return 0


def describe_build(result: BuildResult) -> str:
    lines = [f"{'':10}{'places':>8}{'eligible':>10}{'memorial':>10}"]
    for kind in PlaceKind:
        places = [place for place in result.places if place.kind == kind]
        eligible = [place for place in places if place.eligible]
        memorial = sum(place.memorial for place in eligible)
        lines.append(f"{kind:10}{len(places):>8}{len(eligible):>10}{memorial:>10}")
    lines.append(f"{len(result.facts)} facts. Memorial counts eligible places only. Dropped:")
    reasons = Counter((record.source_id, record.reason.split(":")[0]) for record in result.dropped)
    lines += [
        f"{count:>6}  {source}: {reason}" for (source, reason), count in sorted(reasons.items())
    ]
    return "\n".join(lines)


def run_write(district: str, lang: str, limit: int | None, dry_run: bool) -> int:
    if not config.DATABASE_PATH.exists():
        print("lieudit write: run lieudit build first", file=sys.stderr)
        return 1
    languages = list(Language) if lang == "both" else [Language(lang)]
    with open_database(config.DATABASE_PATH) as connection:
        run = open_run(connection, district)
        if run is None:
            stories = limit_places(stale_inputs(connection, district, languages), limit)
            if dry_run or not stories:
                print(describe_work(district, len(stories)))
                return 0
            run = start_run(connection, district, stories)
        elif dry_run:
            print(describe_work(run.id, remaining_stories(connection, run)))
            return 0
        else:
            print(f"{run.id}: going on with its {len(run.keys)} stories")
        progress = advance(connection, run)
    print(
        f"{run.id}: {progress.verified} of {progress.stories} stories verified, "
        f"{progress.unwritten} unwritten"
    )
    for batch in progress.waiting:
        print(describe_batch(batch))
    if not progress.waiting:
        print("The run is complete: nothing is left to run.")
    return 0


def describe_work(subject: str, stories: int) -> str:
    batches = math.ceil(stories / config.STORIES_PER_BATCH)
    tokens = stories * config.TOKENS_PER_STORY
    return (
        f"{subject}: {stories} stories left, in at least {batches} batches. "
        f"About {tokens:,} tokens, verification included."
    )


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    if arguments.command == "fetch":
        return run_fetch(arguments.source)
    if arguments.command == "build":
        return run_build()
    if arguments.command == "write":
        return run_write(
            arguments.district, arguments.lang, arguments.limit, dry_run=arguments.dry_run
        )
    print(f"lieudit {arguments.command}: not implemented yet", file=sys.stderr)
    return 1
