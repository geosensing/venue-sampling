"""Save receipts and deduplicate candidates across ranked results."""

import fcntl
from pathlib import Path

from . import internet_archive, youtube
from .storage import now, read, save

SOURCES = {"youtube": youtube, "internet_archive": internet_archive}


def plan(venue, platform="youtube"):
    if platform not in SOURCES:
        raise ValueError(f"Unknown platform {platform}")
    if (
        type(venue["depth"]) is not int
        or not 1 <= venue["depth"] <= 50
        or not venue["queries"]
    ):
        raise ValueError("Specify queries and a first-page depth of 1 to 50")
    if any(not q["text"].strip() for q in venue["queries"]):
        raise ValueError("Empty search terms")
    return SOURCES[platform].search_plan(venue)


def search(venue, folder, platform="youtube"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".search.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _collect(venue, folder, platform)


def _collect(venue, folder, platform):
    requests = plan(venue, platform)
    config = folder / "venue.json"
    if config.exists() and read(config) != venue:
        raise ValueError(
            "Changed venue or search protocol requires a new run folder"
        )
    source = folder / "platform.json"
    if source.exists() and read(source) != platform:
        raise ValueError("Use a separate folder for each platform")
    if not source.exists() and config.exists() and platform != "youtube":
        raise ValueError("Existing unmarked run belongs to YouTube")
    save(config, venue)
    save(source, platform)
    videos = {}
    adapter = SOURCES[platform]
    for index, params in enumerate(requests, 1):
        receipt = folder / f"query-{index}.json"
        if not receipt.exists():
            try:
                hits = adapter.query_hits(params)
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
                        dict(rank=i, **hit) for i, hit in enumerate(hits, 1)
                    ],
                ),
            )
        saved = read(receipt)
        if saved["params"] != params:
            raise ValueError(f"Query {index} differs from its saved protocol")
        for hit in saved["hits"]:
            vid = hit["video_id"]
            video = videos.setdefault(
                vid, dict(video_id=vid, hits=[], metadata=hit.get("metadata"))
            )
            video["hits"].append(dict(query=index, rank=hit["rank"]))
    ids = sorted(videos)
    enrich = getattr(adapter, "metadata", None)
    if enrich:
        for start in range(0, len(ids), 50):
            end = start + 50
            batch = ids[start:end]
            path = folder / f"metadata-{start//50+1}.json"
            if not path.exists():
                save(path, dict(retrieved_utc=now(), records=enrich(batch)))
            records = read(path)["records"]
            for vid in batch:
                videos[vid]["metadata"] = records.get(vid)
    result = dict(
        platform=platform,
        venue_id=venue["venue_id"],
        source=f"{platform}_search",
        completed_queries=len(requests),
        videos=[videos[vid] for vid in ids],
    )
    save(folder / "candidates.json", result)
    return result
