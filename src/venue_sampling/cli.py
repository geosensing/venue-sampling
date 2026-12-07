"""Search and sample videos for one listed venue."""

import argparse
import json
from pathlib import Path

import webvtt

from .archive import lookup
from .outputs import targets
from .player import player_cues
from .sample import draw
from .storage import read, save
from .youtube import search, search_plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    plan = sub.add_parser(
        "plan", help="print the prespecified YouTube requests"
    )
    plan.add_argument("venue")
    live = sub.add_parser(
        "search", help="search YouTube and resume saved queries"
    )
    live.add_argument("venue")
    live.add_argument("folder")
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
    player = sub.add_parser(
        "player-cues",
        help="search the public watch-page transcript using local Chrome",
    )
    player.add_argument("video_id")
    player.add_argument(
        "--term",
        action="append",
        default=[],
        help="omit to return every displayed cue",
    )
    player.add_argument("--port", type=int, default=9222)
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
    args = parser.parse_args()
    try:
        if args.action == "plan":
            result = search_plan(read(args.venue))
        elif args.action == "search":
            result = search(read(args.venue), args.folder)
        elif args.action == "player-cues":
            try:
                result = player_cues(args.video_id, args.term, args.port)
            except ImportError:
                parser.exit(
                    1,
                    "Install venue-sampling[player] to read player cues\n",
                )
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
