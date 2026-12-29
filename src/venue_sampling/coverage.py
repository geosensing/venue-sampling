"""Venue-level discoverability under one platform and fixed search protocol."""

from collections import Counter
from math import isfinite
from pathlib import Path

from .discovery import plan
from .frame import render_venue, validate_draw
from .review import decisions
from .storage import read


def venue_result(
    folder: str | Path, venue: dict, platform: str, review: dict | None = None
) -> dict:
    """Read complete or partial search receipts offline.

    Args:
        folder: Directory for this study or search run.
        venue: Rendered branch record with platform query terms.
        platform: Registered content source.
        review: Candidate decisions and the evidence for each.

    Returns:
        Search progress and verification outcome for this branch.

    Raises:
        ValueError: Receipts or review decisions belong to a different run.
    """
    folder = Path(folder)
    queries = plan(venue, platform)
    if folder.exists() and any(folder.iterdir()):
        if read(folder / "venue.json") != venue:
            raise ValueError("Search folder and roster venue differ")
        marker = folder / "platform.json"
        recorded = read(marker) if marker.exists() else "youtube"
        if recorded != platform:
            raise ValueError("Search folder belongs to another platform")
    candidates = set()
    completed = 0
    for index, params in enumerate(queries, 1):
        path = folder / f"query-{index}.json"
        if path.exists():
            receipt = read(path)
            if receipt["params"] != params:
                raise ValueError("Receipt differs from planned query")
            candidates.update(hit["video_id"] for hit in receipt["hits"])
            completed += 1
    pool = {
        "platform": platform,
        "venue_id": venue["venue_id"],
        "source": f"{platform}_search",
        "videos": [{"video_id": vid} for vid in candidates],
    }
    rows = decisions(pool, review) if review is not None else {}
    outcomes = [r["decision"] for r in rows.values()]
    finished = completed == len(queries) and len(rows) == len(candidates)
    if "verified" in outcomes:
        status = "verified"
    elif not finished:
        status = "incomplete"
    elif "ambiguous" in outcomes:
        status = "ambiguous"
    else:
        status = "no_verified_match"
    return {
        "venue_id": venue["venue_id"],
        "status": status,
        "queries_planned": len(queries),
        "queries_completed": completed,
        "candidates": len(candidates),
        "reviewed": len(rows),
        "verified": sum(v == "verified" for v in outcomes),
    }


def coverage(roster: str | Path, platform: str) -> dict:
    """Estimate verified coverage for one platform and roster.

    Args:
        roster: Path to the study roster and its run references.
        platform: Registered content source.

    Returns:
        Venue outcomes, design weights, verified share, and completion bounds.

    Raises:
        ValueError: The roster, draw, or protocol fields are inconsistent.
    """
    roster = Path(roster)
    spec = read(roster)
    rows = []
    seen = set()
    designs = {"listed_set", "probability_sample"}
    if spec["design"] not in designs or not spec["venues"]:
        raise ValueError("Specify a nonempty eligible roster and its design")
    draw = None
    selected = {}
    if "venue_draw" in spec:
        draw = read(roster.parent / spec["venue_draw"])
        if draw is None:
            raise ValueError("Invalid frozen venue draw")
        validate_draw(draw)
        if (
            spec["frame"] != draw["frame"]["frame_id"]
            or spec["design"] != "probability_sample"
        ):
            raise ValueError("Roster does not match its frozen venue draw")
        frozen = read(roster.parent / "protocol.json")
        if platform not in frozen["platforms"] or any(
            frozen[k] != spec[k]
            for k in (
                "publication_year",
                "depth",
                "verification_rule",
                "retrieval_schedule",
            )
        ):
            raise ValueError("Roster differs from frozen protocol")
        selected = {
            row["venue_id"]: render_venue(row, frozen) for row in draw["selected"]
        }
    protocol = spec["protocols"][platform]
    for entry in spec["venues"]:
        venue = read(roster.parent / entry["venue"])
        if venue["venue_id"] in seen:
            raise ValueError("Duplicate venue in roster")
        seen.add(venue["venue_id"])
        if draw is not None and selected.get(venue["venue_id"]) != venue:
            raise ValueError("Roster omits or changes a sampled venue")
        if (
            venue["publication_year"] != spec["publication_year"]
            or venue["depth"] != spec["depth"]
        ):
            raise ValueError("Mixed publication periods or query depths")
        arms = [[q["arm"], q["language"], q["script"]] for q in venue["queries"]]
        if arms != protocol["query_slots"] or (
            platform == "youtube" and venue["region"] != protocol["region"]
        ):
            raise ValueError("Search slots or region differ from protocol")
        run = entry["runs"][platform]
        review = read(roster.parent / run["review"]) if run.get("review") else None
        result = venue_result(roster.parent / run["folder"], venue, platform, review)
        pi = (
            entry.get("inclusion_probability", 1)
            if spec["design"] == "listed_set"
            else entry["inclusion_probability"]
        )
        if (
            type(pi) not in (int, float)
            or not 0 < pi <= 1
            or (spec["design"] == "listed_set" and pi != 1)
        ):
            raise ValueError("Invalid venue inclusion probability for design")
        weight = 1 / pi
        if not isfinite(weight):
            raise ValueError("Nonfinite venue weight")
        rows.append(dict(result, weight=weight))
    if draw is not None and (
        seen != selected.keys()
        or len(seen) != draw["sample_size"]
        or any(
            e["inclusion_probability"] != draw["inclusion_probability"]
            for e in spec["venues"]
        )
    ):
        raise ValueError("Roster omits or changes a sampled venue or its weight")
    weights = Counter()
    for row in rows:
        weights[row["status"]] += row["weight"]
    total = sum(weights.values())
    if not isfinite(total):
        raise ValueError("Nonfinite total venue weight")
    low = weights["verified"] / total
    upper = low + weights["incomplete"] / total
    return {
        "frame": spec["frame"],
        "frame_size": draw["frame_size"] if draw else None,
        "sample_size": len(rows),
        "verification_rule": spec["verification_rule"],
        "retrieval_schedule": spec["retrieval_schedule"],
        "depth": spec["depth"],
        "design": spec["design"],
        "platform": platform,
        "publication_year": spec["publication_year"],
        "protocol": protocol,
        "venues": rows,
        "counts": dict(Counter(r["status"] for r in rows)),
        "verified_share": low if not weights["incomplete"] else None,
        "completion_bounds": [low, upper],
        "upper_if_ambiguous_verify": (
            weights["verified"] + weights["incomplete"] + weights["ambiguous"]
        )
        / total,
    }
