import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from venue_sampling import coverage, plan
from venue_sampling.coverage import venue_result
from venue_sampling.internet_archive import query_hits
from venue_sampling.storage import read, save

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/paharganj"


class CoverageTest(unittest.TestCase):
    def test_real_receipts(self):
        yt = coverage(EXAMPLE / "roster.json", "youtube")
        ia = coverage(EXAMPLE / "roster.json", "internet_archive")
        self.assertIsNone(yt["verified_share"])
        self.assertEqual(yt["completion_bounds"], [0, 1])
        self.assertEqual(ia["verified_share"], 0)
        self.assertEqual(ia["venues"][0]["queries_completed"], 4)
        with self.assertRaises(ValueError):
            venue_result(
                EXAMPLE / "search",
                read(EXAMPLE / "venue.json"),
                "youtube",
                read(EXAMPLE / "review.json"),
            )

    def test_weighting_and_missing_outcomes(self):
        venue = read(EXAMPLE / "venue.json")
        roster = read(EXAMPLE / "roster.json")
        roster.update(design="probability_sample", venues=[])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for vid, pi in [("one", 0.25), ("two", 0.5), ("three", 1)]:
                v = dict(venue, venue_id=vid)
                folder = root / vid
                save(folder / "venue.json", v)
                run = {"folder": vid}
                roster["venues"].append(
                    dict(
                        venue=f"{vid}/venue.json",
                        inclusion_probability=pi,
                        runs={"youtube": run},
                    )
                )
                if vid == "three":
                    continue
                for i, params in enumerate(plan(v), 1):
                    save(
                        folder / f"query-{i}.json",
                        dict(params=params, hits=[dict(video_id="a")]),
                    )
                status = "verified" if vid == "one" else "ambiguous"
                save(
                    folder / "review.json",
                    dict(
                        platform="youtube",
                        source="youtube_search",
                        venue_id=vid,
                        videos=[
                            dict(
                                video_id="a",
                                decision=status,
                                evidence="fixture",
                            )
                        ],
                    ),
                )
                run["review"] = f"{vid}/review.json"
            save(root / "roster.json", roster)
            report = coverage(root / "roster.json", "youtube")
            self.assertAlmostEqual(report["completion_bounds"][0], 4 / 7)
            self.assertAlmostEqual(report["completion_bounds"][1], 5 / 7)
            self.assertEqual(report["upper_if_ambiguous_verify"], 1)
            roster["venues"].append(roster["venues"][0])
            save(root / "roster.json", roster)
            with self.assertRaises(ValueError):
                coverage(root / "roster.json", "youtube")

    def test_sdk_results_and_api_error(self):
        with patch(
            "venue_sampling.internet_archive.search_items",
            return_value=[dict(identifier="example", title="Example")],
        ):
            self.assertEqual(query_hits({})[0]["video_id"], "example")
        with patch(
            "venue_sampling.internet_archive.search_items",
            return_value=[dict(error="bad sort")],
        ):
            with self.assertRaises(ValueError):
                query_hits({})
