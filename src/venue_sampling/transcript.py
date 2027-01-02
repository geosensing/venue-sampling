"""Read caption tracks through the community YouTube transcript client."""

from typing import TYPE_CHECKING

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    YouTubeTranscriptApiException,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


def transcript(
    video_id: str, languages: Sequence[str], terms: Sequence[str] = ()
) -> dict:
    """Fetch a caption track and optionally retain matching cues.

    Args:
        video_id: Platform-local identifier of the selected video.
        languages: Caption language codes in preference order.
        terms: Terms used to filter the source text.

    Returns:
        Caption language, generation status, timing, and cue text.

    Raises:
        ValueError: The requested caption track is unavailable.
    """
    try:
        track = YouTubeTranscriptApi().fetch(video_id, languages=list(languages))
    except YouTubeTranscriptApiException as exc:
        raise ValueError(f"Transcript unavailable ({type(exc).__name__})") from None
    return {
        "platform": "youtube",
        "video_id": video_id,
        "source": "youtube-transcript-api",
        "language": track.language_code,
        "generated": track.is_generated,
        "total_cues": len(track),
        "cues": [
            {"start_s": c.start, "duration_s": c.duration, "text": c.text}
            for c in track
            if not terms or any(t.casefold() in c.text.casefold() for t in terms)
        ],
    }
