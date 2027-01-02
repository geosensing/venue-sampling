"""Draw listed branches before any platform search and prepare their roster."""

import hashlib
import json
import random
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from .discovery import plan
from .storage import save

if TYPE_CHECKING:
    from .schema import SearchProtocol, VenueDraw, VenueFrame, VenueRow


def sample_venues(frame_path: str | Path, count: int, seed: int) -> VenueDraw:
    """Sample distinct branches from a frozen JSON frame.

    Args:
        frame_path: Path to the dated eligible venue frame.
        count: Number of distinct units to select.
        seed: Integer seed for reproducing the draw.

    Returns:
        Selected venue rows, inclusion probability, and frame fingerprint.

    Raises:
        ValueError: The frame, requested sample size, or seed is invalid.
    """
    path = Path(frame_path)
    raw = path.read_bytes()
    frame: VenueFrame = json.loads(raw)
    for key in ("frame_id", "target_population", "eligibility_rule", "source"):
        if not isinstance(frame[key], str) or not frame[key].strip():
            raise ValueError(f"Empty frame field: {key}")
    date.fromisoformat(frame["as_of"])
    if not isinstance(frame["venues"], list):
        raise ValueError("The frame requires an array of eligible venues")
    rows = {}
    for row in frame["venues"]:
        vid = row["venue_id"]
        if (
            not isinstance(vid, str)
            or not vid.strip()
            or vid != vid.strip()
            or vid in rows
        ):
            raise ValueError(f"Invalid or duplicate venue_id: {vid!r}")
        rows[vid] = row
    size = len(rows)
    if type(count) is not int or not 1 <= count <= size:
        raise ValueError(f"Draw size must be between 1 and {size}")
    if type(seed) is not int:
        raise ValueError("Use an integer seed")
    rng = random.Random(seed)  # noqa: S311 — reproducible survey draw
    ids = rng.sample(sorted(rows), count)
    return {
        "frame": {
            "frame_id": frame["frame_id"],
            "target_population": frame["target_population"],
            "eligibility_rule": frame["eligibility_rule"],
            "source": frame["source"],
            "as_of": frame["as_of"],
        },
        "frame_sha256": hashlib.sha256(raw).hexdigest(),
        "method": "simple_random_without_replacement",
        "seed": seed,
        "frame_size": size,
        "sample_size": count,
        "inclusion_probability": count / size,
        "selected": [rows[vid] for vid in ids],
    }


def validate_draw(sample: VenueDraw) -> None:
    """Check the saved selection against its simple random sampling design."""
    selected = sample["selected"]
    size = sample["frame_size"]
    n = sample["sample_size"]
    if (
        sample["method"] != "simple_random_without_replacement"
        or n != len(selected)
        or not 0 < n <= size
        or len({r["venue_id"] for r in selected}) != n
        or sample["inclusion_probability"] != n / size
    ):
        raise ValueError("Inconsistent venue draw")


def render_venue(row: VenueRow, protocol: SearchProtocol) -> dict:
    """Render the search input for a selected branch."""
    queries = [dict(q, text=q["text"].format_map(row)) for q in protocol["queries"]]
    return dict(
        row,
        publication_year=protocol["publication_year"],
        depth=protocol["depth"],
        region=protocol["region"],
        timezone=protocol["timezone"],
        queries=queries,
    )


def prepare(sample: VenueDraw, protocol: SearchProtocol, folder: str | Path) -> dict:
    """Write the exact sampled venues, query inputs, and coverage roster.

    Args:
        sample: Saved draw containing selected units.
        protocol: Search, verification, and retrieval rules.
        folder: Directory for this study or search run.

    Returns:
        Roster linking the selected venues to their search runs.

    Raises:
        ValueError: The draw, protocol, or requested study directory is invalid.
    """
    validate_draw(sample)
    selected = sample["selected"]
    platforms = protocol["platforms"]
    if not platforms or len(set(platforms)) != len(platforms):
        raise ValueError("Specify distinct platforms")
    slots = [[q[k] for k in ("arm", "language", "script")] for q in protocol["queries"]]
    protocols: dict[str, dict] = {p: {"query_slots": slots} for p in platforms}
    if "youtube" in protocols:
        protocols["youtube"]["region"] = protocol["region"]
    roster: dict = {
        k: protocol[k]
        for k in (
            "publication_year",
            "depth",
            "verification_rule",
            "retrieval_schedule",
        )
    }
    roster.update(
        frame=sample["frame"]["frame_id"],
        design="probability_sample",
        venue_draw="venue-draw.json",
        protocols=protocols,
        venues=[],
    )
    folder = Path(folder)
    if folder.exists():
        raise ValueError("Choose a new study directory to preserve earlier draws")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "study"
        save(stage / "venue-draw.json", sample)
        save(stage / "protocol.json", protocol)
        for i, row in enumerate(selected, 1):
            venue = render_venue(row, protocol)
            venue_path = f"venues/{i:04}.json"
            runs = {}
            for p in platforms:
                plan(venue, p)
                runs[p] = {"folder": f"runs/{p}/{i:04}"}
            save(stage / venue_path, venue)
            roster["venues"].append(
                {
                    "venue": venue_path,
                    "inclusion_probability": sample["inclusion_probability"],
                    "runs": runs,
                }
            )
        save(stage / "roster.json", roster)
        stage.rename(folder)
    return roster
