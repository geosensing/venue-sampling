"""Select videos and carry their optional time evidence into a frozen draw."""

import json
import random


def draw(pool, review, seed, count):
    if count < 1:
        raise ValueError("Sample size must be positive")
    if any(
        review[key] != pool[key] for key in ("platform", "venue_id", "source")
    ):
        raise ValueError("Review belongs to a different pool")
    videos = {v["video_id"]: v for v in pool["videos"]}
    rows = {r["video_id"]: r for r in review["videos"]}
    if (
        rows.keys() != videos.keys()
        or len(rows) != len(review["videos"])
        or len(videos) != len(pool["videos"])
    ):
        raise ValueError("Require exactly one review per candidate")
    verified = []
    for vid, row in sorted(rows.items()):
        if (
            row["decision"] not in ("verified", "ambiguous", "excluded")
            or not row["evidence"].strip()
        ):
            raise ValueError(f"Incomplete review for {vid}")
        if row["decision"] == "verified":
            window = row.get("window")
            if window is not None:
                start, end = window["start_s"], window["end_s"]
                metadata = videos[vid]["metadata"]
                if not (
                    type(start) is int
                    and type(end) is int
                    and metadata
                    and 0 <= start < end <= metadata["duration_s"]
                    and window["kind"] in {"instant", "interval"}
                    and (window["kind"] != "instant" or end == start + 1)
                ):
                    raise ValueError(f"Invalid visit window for {vid}")
            verified.append(vid)
    rng = random.Random(seed)
    selected = []
    n = min(count, len(verified))
    for vid in rng.sample(verified, n):
        selected.append(
            dict(
                video_id=vid,
                window=rows[vid].get("window"),
                video_probability=n / len(verified),
            )
        )
    return dict(
        platform=pool["platform"],
        venue_id=pool["venue_id"],
        source=pool["source"],
        seed=seed,
        candidates=len(rows),
        verified_videos=len(verified),
        selected=selected,
    )


def draw_start(sample, video, width):
    """Draw uniformly over integer starts whose full width fits the window."""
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
    t = start + random.Random(json.dumps(key)).randrange(choices)
    return dict(start_s=t, start_probability=1 / choices)
