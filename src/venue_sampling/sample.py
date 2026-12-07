"""Select videos and carry their optional time evidence into a frozen draw."""

import json
import random

from .review import decisions


def draw(pool: dict, review: dict, seed: int, count: int) -> dict:
    """Select distinct verified videos for one branch.

    Args:
        pool: Candidate videos for a single branch and source.
        review: Candidate decisions and the evidence for each.
        seed: Integer seed for reproducing the draw.
        count: Number of distinct units to select.

    Returns:
        Selected video IDs, conditional probabilities, and verified playback windows.

    Raises:
        ValueError: A review, playback window, or sample size is invalid.
    """
    if count < 1:
        raise ValueError("Sample size must be positive")
    videos = {v["video_id"]: v for v in pool["videos"]}
    rows = decisions(pool, review)
    if rows.keys() != videos.keys() or len(videos) != len(pool["videos"]):
        raise ValueError("Require exactly one review per candidate")
    verified = []
    for vid, row in sorted(rows.items()):
        if row["decision"] == "verified":
            window = row.get("window")
            if window is not None:
                start, end = window["start_s"], window["end_s"]
                metadata = videos[vid]["metadata"]
                if not (
                    type(start) is int
                    and type(end) is int
                    and metadata
                    and metadata.get("duration_s") is not None
                    and 0 <= start < end <= metadata["duration_s"]
                    and window["kind"] in {"instant", "interval"}
                    and (window["kind"] != "instant" or end == start + 1)
                ):
                    raise ValueError(f"Invalid visit window for {vid}")
            verified.append(vid)
    rng = random.Random(seed)  # noqa: S311 — reproducible survey draw
    n = min(count, len(verified))
    selected = [
        {
            "video_id": vid,
            "window": rows[vid].get("window"),
            "video_probability": n / len(verified),
        }
        for vid in rng.sample(verified, n)
    ]
    return {
        "platform": pool["platform"],
        "venue_id": pool["venue_id"],
        "source": pool["source"],
        "seed": seed,
        "candidates": len(rows),
        "verified_videos": len(verified),
        "selected": selected,
    }


def draw_start(sample: dict, video: dict, width: int) -> dict | None:
    """Draw uniformly over integer starts whose full width fits the window.

    Args:
        sample: Saved draw containing selected units.
        video: Selected video and verified playback window.
        width: Number of consecutive playback seconds required.

    Returns:
        A sampled start and its probability, or None if the interval is too short.

    Raises:
        ValueError: The requested width is less than one second.
    """
    start, end = video["window"]["start_s"], video["window"]["end_s"]
    choices = end - start - width + 1
    if width < 1:
        raise ValueError("Window width must be positive")
    if choices < 1:
        return None
    key = [
        sample["seed"],
        sample["platform"],
        sample["venue_id"],
        video["video_id"],
        start,
        end,
        width,
    ]
    rng = random.Random(json.dumps(key))  # noqa: S311 — reproducible survey draw
    t = start + rng.randrange(choices)
    return {"start_s": t, "start_probability": 1 / choices}
