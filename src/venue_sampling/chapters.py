"""Recognize YouTube's timestamped chapter lists in creator descriptions."""

import re

_LINE = re.compile(
    r"^\s*(?:[-*•]\s*)?(\d{1,3}:\d{2}(?::\d{2})?)\s*[-\u2013\u2014|]?\s+(.+?)\s*$"
)


def description_chapters(description: str, duration_s: int) -> list[dict]:
    """Parse valid creator chapter lists into bounded playback intervals.

    Args:
        description: Creator-supplied description.
        duration_s: Video duration in seconds.

    Returns:
        Timed chapters, or an empty list if there is no valid chapter list.
    """
    chapters = []
    for line in description.splitlines():
        match = _LINE.fullmatch(line)
        if match:
            parts = [int(p) for p in match[1].split(":")]
            if any(part >= 60 for part in parts[1:]):
                return []
            start = 0
            for part in parts:
                start = start * 60 + part
            chapters.append({"start_s": start, "title": match[2]})
    if len(chapters) < 3 or chapters[0]["start_s"] != 0:
        return []
    ends = [row["start_s"] for row in chapters[1:]] + [duration_s]
    if any(end - row["start_s"] < 10 for row, end in zip(chapters, ends, strict=True)):
        return []
    return [dict(row, end_s=end) for row, end in zip(chapters, ends, strict=True)]
