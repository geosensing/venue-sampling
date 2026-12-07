"""Find term hits in the transcript shown in an existing English YouTube UI."""

import re


def player_cues(video_id, terms, port):
    from playwright.sync_api import Error, sync_playwright

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("Expected an 11-character YouTube video ID")
    if not 1 <= port <= 65535 or any(not term.strip() for term in terms):
        raise ValueError("Check the local Chrome port and search terms")
    url = f"https://www.youtube.com/watch?v={video_id}&hl=en"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(
                f"ws://127.0.0.1:{port}/devtools/browser",
                no_defaults=True,
                timeout=30000,
            )
            page = browser.contexts[0].new_page()
            try:
                session = page.context.new_cdp_session(page)
                session.send(
                    "Emulation.setFocusEmulationEnabled", {"enabled": True}
                )
                page.goto(url, wait_until="domcontentloaded")
                more = page.locator("ytd-watch-metadata #expand:visible").first
                button = page.get_by_role(
                    "button", name="Show transcript", exact=True
                ).first
                if not button.is_visible():
                    more.dispatch_event("click", timeout=15000)
                button.dispatch_event("click", timeout=15000)
                segments = page.locator("transcript-segment-view-model")
                segments.first.wait_for(state="attached", timeout=15000)
                rows = segments.evaluate_all(
                    """items => items.map(el => ({
                    time: el.querySelector('[aria-hidden="true"]').innerText,
                    text: el.querySelector('[role="text"]').innerText
                }))"""
                )
            finally:
                page.close()
    except Error as exc:
        raise ValueError(
            "Transcript could not be read in the player. "
            "Check Chrome access, transcript availability and UI."
        ) from exc
    hits = []
    for row in rows:
        if not terms or any(
            term.casefold() in row["text"].casefold() for term in terms
        ):
            second = 0
            for part in row["time"].split(":"):
                second = second * 60 + int(part)
            hits.append(
                dict(
                    start_s=second, text=row["text"], url=f"{url}&t={second}s"
                )
            )
    return dict(
        video_id=video_id,
        source="youtube_player_transcript",
        visible_cues_read=len(rows),
        terms=terms,
        hits=hits,
    )
