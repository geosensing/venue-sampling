Venue Sampling
==============

For a dated list of eligible venues, what share can a fixed search find in
footage on a given platform? Each branch counts once, however many videos
show it. Freeze the venue list, publication period, query recipes, languages,
result depth, retrieval schedule and verification rule. A sign bearing the
branch address can establish that the camera was there. A spoken mention
can help locate the part of a video to inspect.

Try one venue offline
---------------------

From this checkout run::

    python -m pip install .
    venue-sampling coverage examples/paharganj/roster.json --platform youtube --table

The coverage command reads saved receipts. The YouTube search completed three of
four queries and found three distinct candidates awaiting review. Its outcome
is incomplete. Two other videos showing the shop came from an exact-address
lookup in a separate Delhi corpus. This purposely chosen branch illustrates
the calculation. Estimating a rate for Delhi requires a suitable Delhi roster
and a census or probability draw from it.

Follow a venue from search to evidence
--------------------------------------

1. **Plan.** The roster lists eligible venues, a run directory for each
   venue and platform, and an optional review path for each run. Paths are
   relative to the roster. Preview the exact API requests before using quota::

       venue-sampling plan VENUE --platform SOURCE

2. **Search.** Each receipt records terms, retrieval time, and ranked IDs.
   Repeating the command resumes the same run. Choose a fresh directory
   for a new retrieval. The candidate file retains query and rank for each
   hit, including videos found repeatedly::

       venue-sampling search VENUE RUN_DIR --platform SOURCE

3. **Verify.** Inspect each candidate and record its ID, decision (verified,
   excluded, or ambiguous), and evidence in the review file. See
   examples/paharganj/review.json. Use the platform, venue and source from
   the actual candidate pool. Optional playback windows use whole seconds
   and an exclusive end. The upload date, playback position, and evidence
   of local filming time are distinct.

4. **Estimate.** Every eligible venue stays in the denominator. An absent
   run directory counts as incomplete. One verified appearance settles a
   positive outcome even if another query failed. A completed search with
   all candidates reviewed and none verified contributes zero. Ambiguous
   matches are counted separately and contribute zero under the strict
   verification rule::

       venue-sampling coverage ROSTER --platform SOURCE

5. **Sample evidence.** Save the draw, then request products for the same
   selected IDs. Use a frame at a verified instant or a clip whose entire
   duration fits the visit. Audio and comment targets currently describe
   jobs. The transcript command retrieves a caption track, and the cues
   command searches a supplied WebVTT track::

       venue-sampling draw POOL REVIEW --seed 2025 --count 1 > draw.json
       venue-sampling targets draw.json frame audio transcript comments
       venue-sampling transcript VIDEO_ID --language hi

Measure and denominator
-----------------------

For N eligible branches, count the branches with at least one verified
appearance under the protocol and divide by N. A census uses equal weights.
For a probability sample supply each drawn branch's original inclusion
probability. The estimate divides the sum of inverse-probability weights
of verified branches by the sum for every drawn branch. A listed_set
describes exactly the supplied rows. Search ranks provide no venue weights.

An unresolved outcome leaves verified_share empty. The completion bounds
assign each unresolved outcome first zero, then one. A separate upper value
also counts ambiguous venues as possible matches. These ranges describe
missing verification. Sampling uncertainty depends on the original venue
draw and requires its strata or cluster design for inference.

A secondary question about screen time requires another denominator.
Giving every covered venue one vote, every verified video within that
venue equal probability, and every eligible second within the video equal
probability describes a moment of verified footage. Pooling all seconds
gives longer videos more weight. Which venues are listed, where creators
film, what they publish, which results rank, and what can be verified all
shape this sample. Footage can establish daylight while leaving local clock
time unknown.

Python API and source support
-----------------------------

The CLI uses the same functions as a Python caller::

    from venue_sampling import coverage, draw, plan, search, targets
    from venue_sampling.storage import read

    venue = read("examples/paharganj/venue.json")
    requests = plan(venue, platform="youtube")
    report = coverage("examples/paharganj/roster.json", "youtube")

YouTube uses Google's google-api-python-client for search and metadata,
with YOUTUBE_API_KEY. The community youtube-transcript-api reads available
caption tracks.

Internet Archive is an optional second video catalog used to exercise the
same pipeline. Selecting internet_archive searches archive.org itself. It
requires no account and makes no uploads. On this example four completed
queries returned zero hits. The adapter uses the internetarchive package for
moving-image metadata. Each query requires every token, sorts by identifier,
and restricts the item's public date. YouTube ranks by relevance and accepts
a language preference and region. Each rate describes its own search rules.

To add a video platform, implement search_plan(venue) and query_hits(params)
using its client library, register the module in discovery.SOURCES, and supply
metadata(ids) only if a second request is needed. Return platform-local video
IDs and any available metadata. The shared code saves ranks, recovers
interrupted searches, calculates coverage, and draws evidence. Document the
source's access requirements, search semantics and available outputs.
