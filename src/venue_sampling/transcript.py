"""Read caption tracks through the community YouTube transcript client."""

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    YouTubeTranscriptApiException,
)


def transcript(video_id, languages, terms=()):
    try:
        track = YouTubeTranscriptApi().fetch(video_id, languages=languages)
    except YouTubeTranscriptApiException as exc:
        raise ValueError(
            f"Transcript unavailable ({type(exc).__name__})"
        ) from None
    return dict(
        platform="youtube",
        video_id=video_id,
        source="youtube-transcript-api",
        language=track.language_code,
        generated=track.is_generated,
        total_cues=len(track),
        cues=[
            dict(start_s=c.start, duration_s=c.duration, text=c.text)
            for c in track
            if not terms
            or any(t.casefold() in c.text.casefold() for t in terms)
        ],
    )
