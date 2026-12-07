"""Validate reviewer decisions against a single platform's candidate pool."""


def decisions(pool, review):
    if any(review[k] != pool[k] for k in ("platform", "venue_id", "source")):
        raise ValueError("Review belongs to a different pool")
    candidates = {v["video_id"] for v in pool["videos"]}
    rows = {}
    for row in review["videos"]:
        vid = row["video_id"]
        if vid not in candidates or vid in rows:
            raise ValueError("Unknown or duplicate reviewed video")
        if (
            row["decision"] not in {"verified", "ambiguous", "excluded"}
            or not row["evidence"].strip()
        ):
            raise ValueError(f"Invalid decision or missing evidence for {vid}")
        rows[vid] = row
    return rows
