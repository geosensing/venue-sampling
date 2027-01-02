"""Look up literal address evidence in a frozen YouTube metadata export."""

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING

import isodate

from .chapters import description_chapters

if TYPE_CHECKING:
    from collections.abc import Sequence


def lookup(venue: dict, corpus: str | Path, terms: Sequence[str]) -> dict:
    """Retrieve videos whose descriptions match all supplied venue terms.

    Args:
        venue: Rendered branch record with platform query terms.
        corpus: Path to the frozen JSON-lines metadata export.
        terms: Terms used to filter the source text.

    Returns:
        Candidate pool and fingerprint of the frozen archive.

    Raises:
        ValueError: A lookup term is empty or the archive repeats a video ID.
    """
    raw = Path(corpus).read_bytes()
    if not terms or any(not term.strip() for term in terms):
        raise ValueError("Specify nonempty terms from the venue listing")
    videos = []
    seen = set()
    for line in raw.splitlines():
        row = json.loads(line)
        vid = row["video_id"]
        if vid in seen:
            raise ValueError(f"Duplicate archive video {vid}")
        seen.add(vid)
        if (row.get("published_utc") or "")[:4] != str(venue["publication_year"]):
            continue
        text = (row.get("description") or "").casefold()
        if all(term.casefold() in text for term in terms):
            duration = int(isodate.parse_duration(row["duration"]).total_seconds())
            videos.append(
                {
                    "video_id": vid,
                    "metadata": {
                        "title": row["title"],
                        "description_chapters": description_chapters(
                            row["description"], duration
                        ),
                        "channel_id": row["channel_id"],
                        "published_utc": row["published_utc"],
                        "duration_s": duration,
                        "audio_language": row.get("audio_language"),
                        "recording_date_reported": row.get("recording_date"),
                        "caption_flag": row["content_details"].get("caption"),
                    },
                }
            )
    return {
        "platform": "youtube",
        "venue_id": venue["venue_id"],
        "source": "archive_description_lookup",
        "archive_sha256": hashlib.sha256(raw).hexdigest(),
        "archive_videos": len(seen),
        "publication_year": venue["publication_year"],
        "required_terms": terms,
        "videos": sorted(videos, key=lambda v: v["video_id"]),
    }
