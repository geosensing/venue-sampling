"""JSON contracts for the frame, venue draw, and search protocol."""

from typing import TypedDict


class VenueRow(TypedDict):
    """Additional columns supply query-template fields such as area or name."""

    venue_id: str


class FrameInfo(TypedDict):
    frame_id: str
    target_population: str
    eligibility_rule: str
    source: str
    as_of: str


class VenueFrame(FrameInfo):
    venues: list[VenueRow]


class VenueDraw(TypedDict):
    frame: FrameInfo
    frame_sha256: str
    method: str
    seed: int
    frame_size: int
    sample_size: int
    inclusion_probability: float
    selected: list[VenueRow]


class Query(TypedDict):
    arm: str
    language: str
    script: str
    text: str


class SearchProtocol(TypedDict):
    publication_year: int
    region: str
    timezone: str
    depth: int
    platforms: list[str]
    verification_rule: str
    retrieval_schedule: str
    queries: list[Query]
