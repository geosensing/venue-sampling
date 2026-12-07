import tempfile
import unittest
from pathlib import Path

from venue_sampling import coverage, plan, prepare, sample_venues
from venue_sampling.storage import read, save

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/delhi-branches"


class FrameTest(unittest.TestCase):
    def test_frozen_example_through_coverage(self):
        sample = sample_venues(EXAMPLE / "frame.json", 1, 2026)
        self.assertEqual(sample, read(EXAMPLE / "study/venue-draw.json"))
        self.assertEqual(sample["selected"][0]["venue_id"], "kamla-nagar")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "study"
            roster = prepare(sample, read(EXAMPLE / "protocol.json"), folder)
            self.assertEqual(roster, read(EXAMPLE / "study/roster.json"))
            venue = read(folder / roster["venues"][0]["venue"])
            self.assertIn("कमला नगर", plan(venue)[1]["q"])
            report = coverage(folder / "roster.json", "youtube")
            self.assertEqual(report["venues"][0]["weight"], 6)
            self.assertIsNone(report["verified_share"])
            self.assertEqual(
                (report["frame_size"], report["sample_size"]), (6, 1)
            )
            roster["venues"][0]["inclusion_probability"] = 1
            save(folder / "roster.json", roster)
            with self.assertRaises(ValueError):
                coverage(folder / "roster.json", "youtube")
            with self.assertRaises(ValueError):
                prepare(sample, read(EXAMPLE / "protocol.json"), folder)

    def test_census_order_and_bad_frame(self):
        frame = read(EXAMPLE / "frame.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frame.json"
            frame["venues"].reverse()
            save(path, frame)
            self.assertEqual(
                sample_venues(path, 1, 2026)["selected"],
                sample_venues(EXAMPLE / "frame.json", 1, 2026)["selected"],
            )
            self.assertEqual(
                sample_venues(path, 6, 3)["inclusion_probability"], 1
            )
            with self.assertRaises(ValueError):
                sample_venues(path, 7, 3)
            frame["venues"].append(frame["venues"][0])
            save(path, frame)
            with self.assertRaises(ValueError):
                sample_venues(path, 1, 3)
