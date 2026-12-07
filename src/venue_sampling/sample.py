"""Draw one whole-second playback instant per sampled, reviewed video."""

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
            start, end = row["start_s"], row["end_s"]
            metadata = videos[vid]["metadata"]
            if not (
                type(start) is int
                and type(end) is int
                and metadata
                and 0 <= start < end <= metadata["duration_s"]
            ):
                raise ValueError(f"Invalid visit interval for {vid}")
            verified.append(vid)
    rng = random.Random(seed)
    selected = []
    n = min(count, len(verified))
    for vid in rng.sample(verified, n):
        start, end = rows[vid]["start_s"], rows[vid]["end_s"]
        selected.append(
            dict(
                video_id=vid,
                playback_s=rng.randrange(start, end),
                video_probability=n / len(verified),
                second_probability_given_video=1 / (end - start),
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
