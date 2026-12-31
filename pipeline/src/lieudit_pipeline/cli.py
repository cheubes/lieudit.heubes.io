import argparse
import logging
import math
import sys
from collections import Counter
from collections.abc import Sequence
from importlib.metadata import version

import duckdb
import httpx2

from lieudit_pipeline import config
from lieudit_pipeline.build.normalize import Origin
from lieudit_pipeline.build.places import BuildResult, SourceData, build_places
from lieudit_pipeline.corrections import read_name_corrections
from lieudit_pipeline.db import DatabaseLockedError, open_database, save_build
from lieudit_pipeline.evaluation import (
    EvaluationError,
    evaluated_version,
    load_places,
    measure,
    read_controls,
    write_report,
)
from lieudit_pipeline.exclusions import read_excluded_places
from lieudit_pipeline.export import ExportError, export_district
from lieudit_pipeline.fetch import create_client, fetch_sources, read_manifest
from lieudit_pipeline.llm.run import (
    Control,
    advance,
    describe_batch,
    limit_places,
    open_run,
    remaining_stories,
    stale_inputs,
    start_run,
)
from lieudit_pipeline.models import Language, PlaceKind
from lieudit_pipeline.photos import PhotosError, publish_photos
from lieudit_pipeline.review import (
    TEASER,
    ReviewError,
    VerdictKind,
    prepare_doubts,
    prepare_sample,
    record_verdict,
)
from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.commons import CommonsError
from lieudit_pipeline.stats import describe_stories

COMMANDS = {
    "fetch": "download the sources",
    "build": "build the places and the facts",
    "write": "run one step of the writing of a district",
    "review": "list the stories that a verifier doubts, or record a verdict",
    "export": "publish a district",
    "photos": "publish the photos of the monuments of a district",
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
    write, review, evaluate = commands["write"], commands["review"], commands["eval"]
    for command in (write, commands["export"], commands["photos"]):
        command.add_argument(
            "--district",
            required=True,
            choices=DISTRICTS,
            metavar="ID",
            help="paris-01 to paris-20",
        )
    write.add_argument("--lang", choices=[*Language, "both"], default="both")
    write.add_argument(
        "--limit", type=positive_integer, metavar="N", help="only N places, for a trial"
    )
    write.add_argument(
        "--unwritten", action="store_true", help="also write again the stories rejected 3 times"
    )
    for command in (write, evaluate):
        command.add_argument(
            "--dry-run", action="store_true", help="say what is left to do, and change nothing"
        )
    for command in (review, evaluate):
        command.add_argument("--writer", type=positive_integer, metavar="N", help="prompt version")
        command.add_argument(
            "--verifier", type=positive_integer, metavar="N", help="prompt version"
        )
        command.add_argument(
            "--memorial-verifier",
            type=natural_number,
            metavar="N",
            help="prompt version, 0 for none",
        )

    subject = review.add_mutually_exclusive_group()
    subject.add_argument("--district", choices=DISTRICTS, metavar="ID", help="paris-01 to paris-20")
    subject.add_argument("--eval", action="store_true", help="the stories of the evaluation set")
    action = review.add_mutually_exclusive_group()
    action.add_argument(
        "--lang", choices=list(Language), help="draw a sample of the evaluation set"
    )
    action.add_argument("--record", metavar="KEY", help="record the verdict of the maintainer")
    review.add_argument("--sample", type=positive_integer, default=config.REVIEW_SAMPLE_SIZE)
    review.add_argument("--seed", type=positive_integer)
    review.add_argument("--verdict", choices=list(VerdictKind))
    review.add_argument(
        "--sentences", type=sentence_indexes, default=(), metavar="LIST", help="teaser,0,3"
    )
    review.add_argument("--note", default="")
    return parser


def sentence_indexes(text: str) -> tuple[int, ...]:
    parts = [part.strip() for part in text.split(",")]
    if not all(part == "teaser" or part.isdecimal() for part in parts):
        raise argparse.ArgumentTypeError(f"not a list of sentences: {text}")
    return tuple(TEASER if part == "teaser" else int(part) for part in parts)


def natural_number(text: str) -> int:
    if not text.isdecimal():
        raise argparse.ArgumentTypeError(f"not a number: {text}")
    return int(text)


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
    result = build_places(
        sources,
        read_excluded_places(config.EXCLUSIONS_PATH),
        read_name_corrections(config.CORRECTIONS_PATH),
    )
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


def run_write(district: str, lang: str, limit: int | None, unwritten: bool, dry_run: bool) -> int:
    languages = list(Language) if lang == "both" else [Language(lang)]
    with open_database(config.DATABASE_PATH) as connection:
        take_step(connection, district, languages, limit, dry_run, unwritten=unwritten)
    return 0


def take_step(
    connection: duckdb.DuckDBPyConnection,
    district: str | None,
    languages: Sequence[Language],
    limit: int | None,
    dry_run: bool,
    controls: Sequence[Control] = (),
    unwritten: bool = False,
) -> bool:
    """Move the run of a district or of the evaluation set forward. Says if nothing is left."""
    run = open_run(connection, district)
    if run is None:
        stories = limit_places(stale_inputs(connection, district, languages, unwritten), limit)
        if dry_run or not stories:
            print(describe_work(district or "evaluation set", len(stories)))
            return not stories
        run = start_run(connection, district, stories)
    elif dry_run:
        print(describe_work(run.id, remaining_stories(connection, run)))
        return False
    else:
        print(f"{run.id}: going on with its {len(run.keys)} stories")
    progress = advance(connection, run, controls)
    print(
        f"{run.id}: {progress.verified} of {progress.stories} stories verified, "
        f"{progress.unwritten} unwritten, {progress.needs_review} to review"
    )
    for batch in progress.waiting:
        print(describe_batch(batch))
    if not progress.waiting:
        print("The run is complete: nothing is left to run.")
    return not progress.waiting


def run_review(arguments: argparse.Namespace) -> int:
    # The database of the version under evaluation is known only here.
    if not config.DATABASE_PATH.exists():
        raise ReviewError("no story to review")
    with open_database(config.DATABASE_PATH) as connection:
        if arguments.record:
            if arguments.verdict is None:
                raise ReviewError("--record needs --verdict")
            verdict = record_verdict(
                connection,
                arguments.record,
                VerdictKind(arguments.verdict),
                arguments.sentences,
                arguments.note,
            )
            print(f"{verdict.key}: {verdict.verdict}")
            return 0
        if not arguments.eval and arguments.district is None:
            raise ReviewError("--district or --eval is missing")
        if arguments.lang is None:
            path, count = prepare_doubts(connection, arguments.district)
        elif not arguments.eval:
            raise ReviewError("only the evaluation set is reviewed on a sample")
        else:
            path, count = prepare_sample(
                connection,
                arguments.district,
                Language(arguments.lang),
                arguments.sample,
                arguments.seed,
            )
    print(f"{count} stories to review in {path}")
    return 0


def run_export(district: str) -> int:
    with open_database(config.DATABASE_PATH) as connection:
        result = export_district(connection, district)
    print(f"{district}: {result.published} places published")
    for reason, count in sorted(result.left_out.items()):
        print(f"{count:>6}  left out: {reason}")
    return 0


def run_photos(district: str) -> int:
    with create_client() as client:
        result = publish_photos(client, district)
    print(f"{district}: {result.photos} photos published, {len(result.left_out)} left out")
    for name, reason in result.left_out:
        print(f"  {name}: {reason}")
    print(f"To look at before publishing: {result.sheet}")
    return 0


def run_stats() -> int:
    with open_database(config.DATABASE_PATH) as connection:
        print(describe_stories(connection))
    return 0


def run_evaluation(version: str, dry_run: bool) -> int:
    with open_database(config.DATABASE_PATH) as connection:
        load_places(connection)
        controls = [planted.control for planted in read_controls()]
        complete = take_step(connection, None, list(Language), None, dry_run, controls)
        if complete and not dry_run:
            print(f"Report: {write_report(measure(connection, version))}")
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
    try:
        return run_command(arguments)
    except (
        ReviewError,
        ExportError,
        EvaluationError,
        DatabaseLockedError,
        PhotosError,
        CommonsError,
        httpx2.HTTPError,
    ) as error:
        print(f"lieudit {arguments.command}: {error}", file=sys.stderr)
        return 1


def run_command(arguments: argparse.Namespace) -> int:
    command = arguments.command
    if command == "fetch":
        return run_fetch(arguments.source)
    if command == "build":
        return run_build()
    if command == "photos":
        return run_photos(arguments.district)
    if command == "eval":
        with evaluated_version(
            arguments.writer, arguments.verifier, arguments.memorial_verifier
        ) as version:
            return run_evaluation(version, arguments.dry_run)
    if command == "review" and arguments.eval:
        with evaluated_version(arguments.writer, arguments.verifier, arguments.memorial_verifier):
            return run_review(arguments)
    if not config.DATABASE_PATH.exists():
        print(f"lieudit {command}: run lieudit build first", file=sys.stderr)
        return 1
    if command == "write":
        return run_write(
            arguments.district,
            arguments.lang,
            arguments.limit,
            arguments.unwritten,
            arguments.dry_run,
        )
    if command == "review":
        return run_review(arguments)
    if command == "export":
        return run_export(arguments.district)
    return run_stats()
