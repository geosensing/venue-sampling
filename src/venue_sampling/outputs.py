"""Plan outputs for videos in a frozen draw."""

from .sample import draw_start


def targets(sample, products, seconds=5):
    if seconds < 1:
        raise ValueError("Clip length must be positive")
    result = []
    for video in sample["selected"]:
        for product in sorted(set(products)):
            target = dict(video_id=video["video_id"], product=product)
            if product in {"transcript", "comments"}:
                target["scope"] = "whole_video"
            elif product in {"frame", "audio"}:
                target["scope"] = "verified_visit"
                window = video.get("window")
                width = seconds if product == "audio" else 1
                if not window:
                    target["unavailable_reason"] = "no_verified_time"
                elif product == "audio" and window["kind"] == "instant":
                    target["unavailable_reason"] = "only_an_instant_verified"
                else:
                    moment = draw_start(sample, video, width)
                    if moment is None:
                        target["unavailable_reason"] = "visit_too_short"
                    else:
                        target.update(moment)
                        if product == "audio":
                            target["end_s"] = moment["start_s"] + width
            else:
                raise ValueError(f"Unknown output {product}")
            result.append(target)
    return dict(
        platform=sample["platform"],
        venue_id=sample["venue_id"],
        seed=sample["seed"],
        targets=result,
    )
