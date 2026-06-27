"""Ratio matching and pad dimension calculation."""

import math


def get_enabled_ratios(config) -> list[tuple[str, float]]:
    return [(r["name"], r["value"]) for r in config.target_ratios if r["enabled"]]


def image_ratio(w: int, h: int) -> float:
    """Return the long-side ratio (always >= 1), treating landscape and portrait symmetrically."""
    return max(w, h) / min(w, h)


def find_closest_ratio(w: int, h: int, enabled: list[tuple[str, float]]) -> tuple[str, float, float]:
    """Return (name, target_value, log_diff) for the closest enabled target ratio.

    Uses long-side ratio so 16:9 landscape and 9:16 portrait both match 16:9.
    """
    r = image_ratio(w, h)
    best_name, best_tr, best_diff = enabled[0][0], enabled[0][1], abs(math.log(r) - math.log(enabled[0][1]))
    for name, tr in enabled[1:]:
        diff = abs(math.log(r) - math.log(tr))
        if diff < best_diff:
            best_name, best_tr, best_diff = name, tr, diff
    return best_name, best_tr, best_diff


def is_within_tolerance(diff: float, tolerance_pct: float) -> bool:
    return diff < math.log(1 + tolerance_pct / 100)


def pad_dimensions(w: int, h: int, target_ratio: float) -> tuple[int, int]:
    """Return (new_w, new_h) needed to exactly match target_ratio by padding the shorter side.

    target_ratio is always >= 1 (long/short). The image's long/short ratio is compared
    against it, then the shorter side is padded. Works identically for landscape and portrait.
    """
    r = image_ratio(w, h)
    if abs(r - target_ratio) < 1e-6:
        return w, h
    if w >= h:
        # Landscape: width is the long side
        if r < target_ratio:
            return int(h * target_ratio), h  # pad width
        else:
            return w, int(w / target_ratio)  # pad height
    else:
        # Portrait: height is the long side
        if r < target_ratio:
            return w, int(w * target_ratio)  # pad height
        else:
            return int(h / target_ratio), h  # pad width


def compute_borders(w: int, h: int, new_w: int, new_h: int, alignment: str = "center") -> tuple[int, int, int, int]:
    """Return (left, top, right, bottom) padding borders."""
    if alignment == "center":
        left = (new_w - w) // 2
        top = (new_h - h) // 2
    elif alignment == "top-left":
        left, top = 0, 0
    elif alignment == "top-right":
        left, top = new_w - w, 0
    elif alignment == "bottom-left":
        left, top = 0, new_h - h
    elif alignment == "bottom-right":
        left, top = new_w - w, new_h - h
    else:
        left = (new_w - w) // 2
        top = (new_h - h) // 2
    right = new_w - w - left
    bottom = new_h - h - top
    return left, top, right, bottom
