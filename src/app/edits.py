"""D272: what the case card says after the expert took cracks away in the viewer. Numbers only, no level (rule 5)."""

from __future__ import annotations


def left_after(data: dict | None, removed) -> dict | None:
    """D272: the widest point and the length once the expert took cracks away, for the case card: the same rule as the
    viewer's own numbers (totals in PAGE). None: nothing was taken away."""
    cracks = (data or {}).get("cracks") or []
    gone = {i for i in removed or [] if 0 <= i < len(cracks)}
    if not gone:
        return None
    left = [c for i, c in enumerate(cracks) if i not in gone]
    out = {"removed": len(gone), "left": len(left), "width": None, "length": None, "unit": data.get("unit")}
    if not left:
        return out
    widths = [p[2] for c in left for path in c["paths"] for p in path if p[2] is not None]
    out["width"] = max(widths) if widths else None
    out["length"] = max((c["length"] for c in left if c.get("length") is not None), default=None)
    w, (pw, ph) = data.get("widest"), data.get("size") or (1, 1)
    if w:  # the widest point stays while the crack it sits on is still there
        near = [min((((p[0] - w["x"]) * pw) ** 2 + ((p[1] - w["y"]) * ph) ** 2 for path in c["paths"] for p in path),
                    default=float("inf")) for c in cracks]
        if near.index(min(near)) not in gone:
            out["width"] = w["w"]
    return out
