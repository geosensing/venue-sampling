"""Search and sample videos for one listed venue."""

import argparse
import json
from pathlib import Path

import webvtt

from .archive import lookup
from .coverage import coverage
from .discovery import SOURCES
from .discovery import plan as search_plan
from .discovery import search
from .frame import prepare, sample_venues
from .outputs import targets
from .sample import draw
from .storage import read, save
from .transcript import transcript


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    venues = sub.add_parser(
        "sample-venues",
        help="draw branches from a dated eligible frame offline",
    )
    venues.add_argument("frame")
    venues.add_argument("--count", required=True, type=int)
    venues.add_argument("--seed", required=True, type=int)
    prep = sub.add_parser(
        "prepare",
        help="turn a venue draw and protocol into an offline study roster",
    )
    prep.add_argument("draw")
    prep.add_argument("protocol")
    prep.add_argument("folder")
    plan = sub.add_parser(
        "plan", help="preview the exact requests without contacting a platform"
    )
    plan.add_argument("venue")
    live = sub.add_parser("search", help="run or resume a platform search")
    live.add_argument("venue")
    live.add_argument("folder")
    for cmd in (plan, live):
        cmd.add_argument("--platform", choices=SOURCES, default="youtube")
    archive = sub.add_parser(
        "archive", help="match terms in a frozen metadata export"
    )
    archive.add_argument("venue")
    archive.add_argument("corpus", help="mw_youtube video_metadata.jsonl")
    archive.add_argument("output")
    archive.add_argument("--term", action="append", required=True)
    sample = sub.add_parser("draw", help="sample from reviewed venue visits")
    sample.add_argument("pool")
    sample.add_argument("review")
    sample.add_argument("--seed", type=int, required=True)
    sample.add_argument("--count", type=int, default=2)
    cues = sub.add_parser(
        "cues", help="look for timestamped terms in a supplied WebVTT track"
    )
    cues.add_argument("track", type=Path)
    cues.add_argument("--video-id", required=True)
    cues.add_argument("--language", required=True)
    cues.add_argument(
        "--source", required=True, help="caption track provenance"
    )
    cues.add_argument("--term", required=True, action="append")
    track = sub.add_parser(
        "transcript",
        help="get a YouTube transcript, optionally filter by term",
    )
    track.add_argument("video_id")
    track.add_argument(
        "--language",
        action="append",
        required=True,
        help="track language, repeat in preference order",
    )
    track.add_argument("--term", action="append", default=[])
    outputs = sub.add_parser(
        "targets", help="plan outputs for a saved video draw"
    )
    outputs.add_argument("draw")
    outputs.add_argument(
        "products",
        nargs="+",
        choices=["transcript", "comments", "frame", "audio"],
    )
    outputs.add_argument("--clip-seconds", type=int, default=5)
    report = sub.add_parser(
        "coverage",
        help="summarize all eligible venue rows from saved receipts",
    )
    report.add_argument("roster")
    report.add_argument(
        "--table", action="store_true", help="show one readable row per venue"
    )
    report.add_argument("--platform", required=True, choices=SOURCES)
    args = parser.parse_args()
    try:
        if args.action == "sample-venues":
            result = sample_venues(args.frame, args.count, args.seed)
        elif args.action == "prepare":
            result = prepare(read(args.draw), read(args.protocol), args.folder)
        elif args.action == "coverage":
            result = coverage(args.roster, args.platform)
            if args.table:
                print("Venue | Queries | Candidates | Reviewed | Outcome")
                for row in result["venues"]:
                    progress = (
                        "{queries_completed}/{queries_planned}".format_map(row)
                    )
                    print(
                        row["venue_id"],
                        progress,
                        row["candidates"],
                        row["reviewed"],
                        row["status"],
                        sep=" | ",
                    )
                share = result["verified_share"]
                label = "unresolved" if share is None else f"{share:.1%}"
                lo, hi = result["completion_bounds"]
                print(f"Verified share: {label}.")
                print(f"Completion bounds: {lo:.1%} to {hi:.1%}.")
                return
        elif args.action == "plan":
            result = search_plan(read(args.venue), args.platform)
        elif args.action == "search":
            result = search(read(args.venue), args.folder, args.platform)
        elif args.action == "transcript":
            result = transcript(args.video_id, args.language, args.term)
        elif args.action == "targets":
            result = targets(read(args.draw), args.products, args.clip_seconds)
        elif args.action == "archive":
            result = lookup(read(args.venue), args.corpus, args.term)
            save(args.output, result)
        elif args.action == "draw":
            result = draw(
                read(args.pool), read(args.review), args.seed, args.count
            )
        else:
            result = dict(
                video_id=args.video_id,
                language=args.language,
                source=args.source,
                cues=[
                    dict(start=c.start, end=c.end, text=c.text)
                    for c in webvtt.read(str(args.track))
                    if any(
                        t.casefold() in c.text.casefold() for t in args.term
                    )
                ],
            )
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
