# venue-sampling

[![PyPI](https://img.shields.io/badge/PyPI-unreleased-lightgrey)](https://github.com/geosensing/venue-sampling/releases)
[![CI](https://github.com/geosensing/venue-sampling/actions/workflows/ci.yml/badge.svg)](https://github.com/geosensing/venue-sampling/actions/workflows/ci.yml)
[![Docs](https://github.com/geosensing/venue-sampling/actions/workflows/docs.yml/badge.svg)](https://geosensing.github.io/venue-sampling/)
[![Python](https://img.shields.io/badge/Python-3.14%2B-blue)](https://github.com/geosensing/venue-sampling/blob/main/pyproject.toml)

<!-- SPHINX-START -->

For a dated list of eligible venues, what share can a fixed search find in footage on a given platform? Each branch counts once, however many videos show it. Freeze the venue list, publication period, query recipes, languages, result depth, retrieval schedule and verification rule. A sign bearing the branch address can establish that the camera was there. A spoken mention can help locate the part of a video to inspect.

## Start with the population

The target population says which branches you want to describe. The frame is the dated list you can actually sample. Supply one JSON object with frame_id, target_population, eligibility_rule, source, as_of (YYYY-MM-DD) and venues (an array of eligible rows). Give each distinct branch a unique string venue_id. Extra columns supply local names, addresses, or terms for query templates. Resolve duplicate listings and eligibility before the draw.

The complete worked frame is examples/delhi-branches/frame.json. It contains six branches listed on the operator's own site on December 6, 2026. The publication window can differ from this date. For example, a 2025 query about these branches describes the retrospective visibility of the 2026 list. A claim about the 2025 population would require a suitable 2025 frame.

From a local checkout, install the package and reproduce the selection. The example runs offline after installation.

    git clone https://github.com/geosensing/venue-sampling.git
    cd venue-sampling
    python -m pip install .
    venue-sampling sample-venues examples/delhi-branches/frame.json --count 1 --seed 2026 > selected.json
    venue-sampling prepare selected.json examples/delhi-branches/protocol.json my-study
    venue-sampling plan my-study/venues/0001.json --platform youtube
    venue-sampling coverage my-study/roster.json --platform youtube --table

The selected branch is Kamla Nagar, E-123. Each of the six branches had probability 1/6 of selection and a design weight of 6. The sample file records the seed, frame fingerprint, N, n, probability and selected rows. Increasing n to N gives a census. The package currently draws a simple random sample without replacement. The checked-in Paharganj footage came from a separate deliberately selected demonstration.

## Pipeline contracts

All native inputs, outputs and receipts use JSON. The CLI prints JSON unless you request a coverage table. Python callers pass the equivalent dictionaries. The frame and roster arguments to sample_venues and coverage are file paths. The storage.read function loads files for commands that take dictionaries.

- **sample_venues(frame_path, count, seed)** consumes the frame described above. Returns frame (metadata), frame_sha256, method, seed, frame_size, sample_size, inclusion_probability and selected (original venue rows). The eligible rows are sorted by ID before drawing.
- **prepare(sample, protocol, folder)** consumes that draw plus a protocol with publication_year, region, timezone, depth, platforms, verification_rule, retrieval_schedule and queries. Each query contains arm, language, script and text with placeholders such as {area}. Writes a new study directory with the frozen draw, protocol, one rendered venue input per selected branch and a roster. The roster stores per-venue input paths, inclusion probabilities and per-platform run paths.
- **plan(venue, platform)** takes a rendered venue and returns an ordered array of platform request dictionaries. **search(venue, folder, platform)** executes that plan. Each receipt has params, retrieved_utc and hits (rank, video_id). Empty hits are a completed zero. The completed pool has platform, venue_id, source, completed_queries and videos. Each video has video_id, hits (query, rank) and metadata or null.
- **Review** is a researcher input. It repeats platform, venue_id and source from the pool. Its videos array contains video_id, decision and evidence. An optional window contains kind (instant or interval), start_s and end_s in playback seconds, end exclusive. In the study roster set the run's review field to the review JSON path relative to roster.json.
- **coverage(roster_path, platform)** reads the selected venue rows, receipts and reviews. Its venues array reports venue_id, status, queries_planned, queries_completed, candidates, reviewed, verified and weight. Across venues it returns frame_size (when a draw is linked), sample_size, counts, verified_share (number or null), completion_bounds and upper_if_ambiguous_verify. Keep protocol.json beside a prepared roster. Coverage renders the selected branches again from the saved draw and protocol to check the search inputs. This stage requires no sampled videos.
- **draw(pool, review, seed, count)** samples verified videos within one branch after every candidate has a review decision. It returns platform, venue_id, source, seed, candidates, verified_videos and selected. Each selected row has video_id, video_probability and window (object or null).
- **targets(draw, products, seconds=5)** returns platform, venue_id, seed and targets. Each target has video_id, product and scope. Timed targets have start_s and start_probability, plus end_s for clips. An unavailable target has unavailable_reason. These are sampling instructions. The YouTube transcript collector takes a video ID and preferred track languages and returns language, generated, total_cues and cues (start_s, duration_s, text), alongside platform, video_id and source. Local WebVTT and external corpus imports retain their native input formats.

## Measure and denominator

For N eligible branches, count the branches with at least one verified appearance under the protocol and divide by N. A census uses equal weights. For a probability sample supply each drawn branch's original inclusion probability. The estimate divides the sum of inverse-probability weights of verified branches by the sum for every drawn branch. A listed_set describes exactly the supplied rows. Search ranks provide no venue weights.

An unresolved outcome leaves verified_share empty. The completion bounds assign each unresolved outcome first zero, then one. A separate upper value also counts ambiguous venues as possible matches. These ranges describe missing verification. Sampling uncertainty depends on the original venue draw and requires its strata or cluster design for inference.

A secondary question about screen time requires another denominator. Giving every covered venue one vote, every verified video within that venue equal probability, and every eligible second within the video equal probability describes a moment of verified footage. Pooling all seconds gives longer videos more weight. Which venues are listed, where creators film, what they publish, which results rank, and what can be verified all shape this sample. Footage can establish daylight while leaving local clock time unknown.

## Python API and source support

The CLI uses the same functions as a Python caller:

    from venue_sampling import coverage, plan, prepare, sample_venues
    from venue_sampling.storage import read

    base = "examples/delhi-branches"
    sample = sample_venues(f"{base}/frame.json", count=1, seed=2026)
    venue = read(f"{base}/study/venues/0001.json")
    requests = plan(venue, platform="youtube")
    report = coverage(f"{base}/study/roster.json", "youtube")

YouTube uses Google's google-api-python-client for search and metadata, with YOUTUBE_API_KEY. The community youtube-transcript-api reads available caption tracks.

Internet Archive is an optional second video catalog used to exercise the same pipeline. Selecting internet_archive searches archive.org itself. It requires no account and makes no uploads. On this example four completed queries returned zero hits. The adapter uses the internetarchive package for moving-image metadata. Each query requires every token, sorts by identifier, and restricts the item's public date. YouTube ranks by relevance and accepts a language preference and region. Each rate describes its own search rules.

To add a video platform, implement search_plan(venue) and query_hits(params) using its client library, register the module in discovery.SOURCES, and supply metadata(ids) only if a second request is needed. Return platform-local video IDs and any available metadata. The shared code saves ranks, recovers interrupted searches, calculates coverage, and draws evidence. Document the source's access requirements, search semantics and available outputs.
