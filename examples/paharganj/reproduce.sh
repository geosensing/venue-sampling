#!/bin/sh
# Run from the repository root after installing venue-sampling.
# The offline example needs no credentials or external files.
set -eu
example=examples/paharganj
case "${1:-draw}" in
  draw)
    venue-sampling draw "$example/archive.json" "$example/review.json" --seed 2025 --count 1
    ;;
  targets)
    venue-sampling targets "$example/draw.json" transcript comments frame audio
    ;;
  plan)
    venue-sampling plan "$example/venue.json"
    ;;
  search)
    venue-sampling search "$example/venue.json" "${2:?supply a run directory}"
    ;;
  archive)
    venue-sampling archive "$example/venue.json" "${2:?supply video_metadata.jsonl}" "${3:?supply an output JSON path}" --term 2243 --term Paharganj --term 'Sita Ram'
    ;;
  cue)
    venue-sampling transcript cRmxO_oOvZ8 --language hi --term 'पहली लोकेशन'
    ;;
  *)
    echo 'Usage: reproduce.sh [draw|targets|plan|search FOLDER|archive SOURCE OUTPUT|cue]' >&2
    exit 2
    ;;
esac
