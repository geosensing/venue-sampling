"""JSON contracts for the frame, venue draw, and search protocol."""

from typing import TypedDict


class VenueRow(TypedDict):
    """Additional columns supply query-template fields such as area or name."""

    venue_id: str


class FrameInfo(TypedDict):
    """Provenance and eligibility rules for a frozen venue list."""

    frame_id: str
    target_population: str
    eligibility_rule: str
    source: str
    as_of: str


class VenueFrame(FrameInfo):
    """Frame metadata and eligible branches."""

    venues: list[VenueRow]


class VenueDraw(TypedDict):
    """Selected branches and their common design probability."""

    frame: FrameInfo
    frame_sha256: str
    method: str
    seed: int
    frame_size: int
    sample_size: int
    inclusion_probability: float
    selected: list[VenueRow]


class Query(TypedDict):
    """Terms, language, script, and search arm for a single request."""

    arm: str
    language: str
    script: str
    text: str


class SearchProtocol(TypedDict):
    """Platform effort and verification rules applied to each selected branch."""

    publication_year: int
    region: str
    timezone: str
    depth: int
    platforms: list[str]
    verification_rule: str
    retrieval_schedule: str
    queries: list[Query]
