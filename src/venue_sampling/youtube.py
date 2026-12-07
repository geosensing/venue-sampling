"""First-page, relevance-ranked YouTube searches for a single listed venue."""

import os

import isodate
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .chapters import description_chapters


def search_plan(venue):
    year = venue["publication_year"]
    return [
        dict(
            part="snippet",
            type="video",
            order="relevance",
            q=query["text"],
            regionCode=venue["region"],
            relevanceLanguage=query["language"],
            maxResults=venue["depth"],
            publishedAfter=f"{year:04}-01-01T00:00:00Z",
            publishedBefore=f"{year:04}-12-31T23:59:59Z",
        )
        for query in venue["queries"]
    ]


def request(resource, params):
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        raise ValueError("Set YOUTUBE_API_KEY to run a live YouTube search")
    try:
        with build("youtube", "v3", developerKey=key) as client:
            endpoint = (
                client.search() if resource == "search" else client.videos()
            )
            return endpoint.list(**params).execute()["items"]
    except HttpError as exc:
        raise ValueError(
            f"YouTube {resource} HTTP {exc.resp.status}: {exc.reason}"
        ) from None
    except OSError as exc:
        raise ValueError(
            f"YouTube connection failed ({type(exc).__name__})"
        ) from None


def query_hits(params):
    return [
        dict(video_id=hit["id"]["videoId"])
        for hit in request("search", params)
    ]


def metadata(batch):
    details = request(
        "videos",
        dict(
            part="snippet,contentDetails,recordingDetails",
            id=",".join(batch),
        ),
    )
    records = {}
    for item in details:
        snippet = item["snippet"]
        content = item["contentDetails"]
        duration = int(
            isodate.parse_duration(content["duration"]).total_seconds()
        )
        records[item["id"]] = dict(
            description_chapters=description_chapters(
                snippet["description"], duration
            ),
            title=snippet["title"],
            description=snippet["description"],
            channel_id=snippet["channelId"],
            published_utc=snippet["publishedAt"],
            audio_language=snippet.get("defaultAudioLanguage"),
            recording_date_reported=item.get("recordingDetails", {}).get(
                "recordingDate"
            ),
            duration_s=duration,
            caption_flag=content.get("caption"),
        )
    return records
