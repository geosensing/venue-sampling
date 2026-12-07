"""First-page, relevance-ranked YouTube searches for a single listed venue."""

import fcntl
import os
from pathlib import Path

import isodate
import requests

from .chapters import description_chapters
from .storage import now, read, save


def search_plan(venue):
    year = venue["publication_year"]
    if not 1 <= venue["depth"] <= 50 or not venue["queries"]:
        raise ValueError("Specify queries and a first-page depth of 1 to 50")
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
        raise ValueError("Set YOUTUBE_API_KEY to run a live search")
    try:
        response = requests.get(
            f"https://www.googleapis.com/youtube/v3/{resource}",
            params=params,
            headers={"X-Goog-Api-Key": key},
            timeout=30,
        )
    except requests.RequestException as exc:
        raise ValueError(f"YouTube connection failed ({type(exc).__name__})")
    if not response.ok and not response.content:
        raise ValueError(f"YouTube {resource} HTTP {response.status_code}")
    body = response.json()
    if not response.ok:
        reasons = body.get("error", {}).get("errors", [])
        reason = ", ".join(e.get("reason", "unknown") for e in reasons)
        raise ValueError(
            f"YouTube {resource} HTTP {response.status_code} {reason}"
        )
    return body["items"]


def search(venue, folder, fetch=request):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".search.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _collect(venue, folder, fetch)


def _collect(venue, folder, fetch):
    plan = search_plan(venue)
    protocol = folder / "venue.json"
    if protocol.exists() and read(protocol) != venue:
        raise ValueError(
            "Changed venue or search protocol requires a new run folder"
        )
    save(protocol, venue)
    candidates = {}
    for index, params in enumerate(plan, 1):
        receipt = folder / f"query-{index}.json"
        if not receipt.exists():
            try:
                hits = fetch("search", params)
            except ValueError as exc:
                save(
                    folder / "last-search-error.json",
                    dict(
                        query=index,
                        params=params,
                        observed_utc=now(),
                        error=str(exc),
                    ),
                )
                raise
            save(
                receipt,
                dict(
                    params=params,
                    retrieved_utc=now(),
                    hits=[
                        dict(rank=rank, video_id=hit["id"]["videoId"])
                        for rank, hit in enumerate(hits, 1)
                    ],
                ),
            )
        for hit in read(receipt)["hits"]:
            candidates.setdefault(hit["video_id"], []).append(
                {"query": index, "rank": hit["rank"]}
            )

    ids = sorted(candidates)
    videos = []
    for start in range(0, len(ids), 50):
        end = start + 50
        batch = ids[start:end]
        receipt = folder / f"metadata-{start // 50 + 1}.json"
        if not receipt.exists():
            details = fetch(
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
                    recording_date_reported=item.get(
                        "recordingDetails", {}
                    ).get("recordingDate"),
                    duration_s=duration,
                    caption_flag=content.get("caption"),
                )
            save(receipt, dict(retrieved_utc=now(), records=records))
        records = read(receipt)["records"]
        for vid in batch:
            videos.append(
                dict(
                    video_id=vid,
                    hits=candidates[vid],
                    metadata=records.get(vid),
                )
            )
    result = dict(
        platform="youtube",
        venue_id=venue["venue_id"],
        source="youtube_search",
        completed_queries=len(plan),
        videos=videos,
    )
    save(folder / "candidates.json", result)
    return result
