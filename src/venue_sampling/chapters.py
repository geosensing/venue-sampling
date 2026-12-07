"""Recognize YouTube's timestamped chapter lists in creator descriptions."""

import re

_LINE = re.compile(
    r"^\s*(?:[-*•]\s*)?(\d{1,3}:\d{2}(?::\d{2})?)\s*[-–—|]?\s+(.+?)\s*$"
)


def description_chapters(description, duration_s):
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
            chapters.append(dict(start_s=start, title=match[2]))
    if len(chapters) < 3 or chapters[0]["start_s"] != 0:
        return []
    ends = [row["start_s"] for row in chapters[1:]] + [duration_s]
    if any(end - row["start_s"] < 10 for row, end in zip(chapters, ends)):
        return []
    return [dict(row, end_s=end) for row, end in zip(chapters, ends)]
