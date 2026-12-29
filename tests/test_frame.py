import tempfile
import unittest
from pathlib import Path

import pytest

from venue_sampling import coverage, plan, prepare, sample_venues
from venue_sampling.storage import read, save

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/delhi-branches"


class FrameTest(unittest.TestCase):
    def test_frozen_example_through_coverage(self):
        sample = sample_venues(EXAMPLE / "frame.json", 1, 2026)
        assert sample == read(EXAMPLE / "study/venue-draw.json")
        assert sample["selected"][0]["venue_id"] == "kamla-nagar"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "study"
            roster = prepare(sample, read(EXAMPLE / "protocol.json"), folder)
            assert roster == read(EXAMPLE / "study/roster.json")
            venue = read(folder / roster["venues"][0]["venue"])
            assert "कमला नगर" in plan(venue)[1]["q"]
            report = coverage(folder / "roster.json", "youtube")
            assert report["venues"][0]["weight"] == 6
            assert report["verified_share"] is None
            assert (report["frame_size"], report["sample_size"]) == (6, 1)
            roster["venues"][0]["inclusion_probability"] = 1
            save(folder / "roster.json", roster)
            with pytest.raises(ValueError, match="Roster omits"):
                coverage(folder / "roster.json", "youtube")
            with pytest.raises(ValueError, match="Choose a new study"):
                prepare(sample, read(EXAMPLE / "protocol.json"), folder)

    def test_census_order_and_bad_frame(self):
        frame = read(EXAMPLE / "frame.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "frame.json"
            frame["venues"].reverse()
            save(path, frame)
            assert (
                sample_venues(path, 1, 2026)["selected"]
                == sample_venues(EXAMPLE / "frame.json", 1, 2026)["selected"]
            )
            assert sample_venues(path, 6, 3)["inclusion_probability"] == 1
            with pytest.raises(ValueError, match="Draw size"):
                sample_venues(path, 7, 3)
            frame["venues"].append(frame["venues"][0])
            save(path, frame)
            with pytest.raises(ValueError, match="duplicate venue_id"):
                sample_venues(path, 1, 3)


def test_revalidate_frozen_draw(tmp_path):
    folder = tmp_path / "study"
    sample = sample_venues(EXAMPLE / "frame.json", 1, 2026)
    roster = prepare(sample, read(EXAMPLE / "protocol.json"), folder)
    path = folder / "roster.json"
    venue_path = folder / roster["venues"][0]["venue"]
    venue = read(venue_path)
    save(venue_path, dict(venue, address="Another branch"))
    with pytest.raises(ValueError, match="sampled venue"):
        coverage(path, "youtube")
    venue["queries"][0]["text"] = "unrelated search"
    save(venue_path, venue)
    with pytest.raises(ValueError, match="sampled venue"):
        coverage(path, "youtube")
    save(venue_path, read(EXAMPLE / "study/venues/0001.json"))
    save(folder / "venue-draw.json", dict(sample, frame_size=12))
    with pytest.raises(ValueError, match="Inconsistent venue draw"):
        coverage(path, "youtube")
