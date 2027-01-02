"""Search public moving-image items in the Internet Archive metadata index."""

import json
from functools import partial
from typing import TYPE_CHECKING

from internetarchive import search_items
from requests.exceptions import RequestException

if TYPE_CHECKING:
    from requests import Response


def search_plan(venue: dict) -> list[dict]:
    """Translate a venue protocol into ordered platform requests.

    Args:
        venue: Rendered branch record with platform query terms.

    Returns:
        Ordered platform request dictionaries.
    """
    year = venue["publication_year"]
    window = f"[{year:04}-01-01T00:00:00Z TO {year:04}-12-31T23:59:59Z]"
    plan = []
    for query in venue["queries"]:
        terms = " AND ".join(
            json.dumps(token, ensure_ascii=False) for token in query["text"].split()
        )
        expression = f"mediatype:movies AND publicdate:{window}"
        plan.append(
            {
                "query": f"{expression} AND ({terms})",
                "fields": ["identifier", "title", "publicdate"],
                "sorts": ["identifier asc"],
                "params": {"page": 1, "rows": venue["depth"]},
            }
        )
    return plan


# The SDK iterates a missing response.docs as an empty page.
def _check_page(response: Response, *, depth: int, **_kwargs: object) -> None:
    """Reject failed or truncated first pages before saving a receipt.

    Args:
        response: HTTP response from the archive.
        depth: Maximum number of requested results.
        **_kwargs: Additional arguments passed by Requests.

    Raises:
        ValueError: The response does not contain a complete results page.
    """
    if response.is_redirect:
        return
    response.raise_for_status()
    payload = response.json()
    page = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(page, dict):
        raise ValueError("Internet Archive returned an invalid search page")
    count, docs = page.get("numFound"), page.get("docs")
    if (
        type(count) is not int
        or count < 0
        or not isinstance(docs, list)
        or len(docs) != min(count, depth)
    ):
        raise ValueError("Internet Archive returned an incomplete search page")


def query_hits(params: dict) -> list[dict]:
    """Retrieve one ranked page and retain platform-local video identifiers.

    Args:
        params: Parameters for the source API request.

    Returns:
        Candidate records in source order.

    Raises:
        ValueError: The platform did not return a valid search page.
    """
    try:
        results = search_items(
            **params,
            max_retries=0,
            request_kwargs={
                "timeout": 30,
                "hooks": {
                    "response": partial(_check_page, depth=params["params"]["rows"])
                },
            },
        )
        items = list(results)
        if any("error" in item or "identifier" not in item for item in items):
            raise ValueError("Internet Archive returned an invalid search page")
        return [
            {
                "video_id": item["identifier"],
                "metadata": {
                    "title": item.get("title"),
                    "published_utc": item.get("publicdate"),
                    "url": f"https://archive.org/details/{item['identifier']}",
                },
            }
            for item in items
        ]
    except (RequestException, OSError) as exc:
        raise ValueError(
            f"Internet Archive search failed ({type(exc).__name__})"
        ) from None
