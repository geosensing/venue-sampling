import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from venue_sampling.chapters import description_chapters
from venue_sampling.discovery import search
from venue_sampling.outputs import targets
from venue_sampling.sample import draw
from venue_sampling.storage import read

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/paharganj"


class VenueTest(unittest.TestCase):
    def test_sample_matches_reviewed_example(self):
        pool = read(EXAMPLE / "archive.json")
        review = read(EXAMPLE / "review.json")
        self.assertEqual(
            draw(pool, review, 2025, 1), read(EXAMPLE / "draw.json")
        )
        self.assertEqual(len(draw(pool, review, 2025, 7)["selected"]), 2)
        review["videos"].pop()
        with self.assertRaises(ValueError):
            draw(pool, review, 0, 1)

    def test_interval_bounds_and_ambiguous(self):
        pool = read(EXAMPLE / "archive.json")
        review = read(EXAMPLE / "review.json")
        review["videos"][0]["window"]["end_s"] = 100000
        with self.assertRaises(ValueError):
            draw(pool, review, 0, 1)
        for row in review["videos"]:
            row["decision"] = "ambiguous"
        self.assertEqual(draw(pool, review, 0, 1)["selected"], [])

    def test_checkpoint_empty_rank_duplicate_and_error(self):
        venue = read(EXAMPLE / "venue.json")
        calls = []

        def fetch(resource, params):
            calls.append(resource)
            if len(calls) == 1:
                return []
            if len(calls) == 2:
                raise ValueError("rate limited")
            if resource == "search":
                return [{"id": {"videoId": "abcdef12345"}}]
            return []

        with (
            tempfile.TemporaryDirectory() as d,
            patch("venue_sampling.youtube.request", side_effect=fetch),
        ):

            with self.assertRaises(ValueError):
                search(venue, d)
            self.assertFalse((Path(d) / "candidates.json").exists())
            result = search(venue, d)
            self.assertEqual(calls, ["search"] * 5 + ["videos"])
            self.assertEqual(len(result["videos"]), 1)
            self.assertEqual(
                [h["query"] for h in result["videos"][0]["hits"]], [2, 3, 4]
            )
            self.assertIsNone(result["videos"][0]["metadata"])
            self.assertEqual(search(venue, d), result)
            self.assertEqual(len(calls), 6)
            with self.assertRaises(ValueError):
                search(dict(venue, depth=5), d)

    def test_output_choices_leave_selection_and_frame_fixed(self):
        pool, review = read(EXAMPLE / "archive.json"), read(
            EXAMPLE / "review.json"
        )
        review["videos"][0]["window"] = dict(
            kind="interval", start_s=100, end_s=150
        )
        sample = draw(pool, review, 2025, 1)
        frame = targets(sample, ["frame"])["targets"][0]
        combined = targets(
            sample, ["transcript", "frame", "audio", "comments"]
        )["targets"]
        self.assertIn(frame, combined)
        audio_second = targets(sample, ["audio"], 1)["targets"][0]
        self.assertEqual(audio_second["start_s"], frame["start_s"])
        self.assertEqual(combined[0]["end_s"] - combined[0]["start_s"], 5)
        self.assertLessEqual(combined[0]["end_s"], 150)
        del review["videos"][0]["window"]
        untimed = draw(pool, review, 2025, 1)
        jobs = targets(untimed, ["comments", "frame"])["targets"]
        self.assertEqual(jobs[0]["scope"], "whole_video")
        self.assertEqual(jobs[1]["unavailable_reason"], "no_verified_time")
        self.assertEqual(untimed["selected"][0]["video_id"], frame["video_id"])

    def test_creator_chapters(self):
        text = "0:00 Intro\n0:25 Sita Ram\n2:13 Next stop"
        self.assertEqual(
            description_chapters(text, 181)[1],
            dict(start_s=25, end_s=133, title="Sita Ram"),
        )
        self.assertEqual(description_chapters(text, 135), [])
        self.assertEqual(description_chapters("Open 8:00 to 18:00", 360), [])

    def test_caption_offsets(self):
        with tempfile.TemporaryDirectory() as folder:
            track = Path(folder) / "example.vtt"
            track.write_text(
                "WEBVTT\n\n00:02:10.500 --> 00:02:13.000\nपहाड़गंज\n"
            )
            output = subprocess.check_output(
                [
                    "venue-sampling",
                    "cues",
                    str(track),
                    "--video-id",
                    "demo",
                    "--language",
                    "hi",
                    "--source",
                    "synthetic test",
                    "--term",
                    "पहाड़गंज",
                ],
                text=True,
            )
            self.assertEqual(
                json.loads(output)["cues"][0]["start"], "00:02:10.500"
            )
