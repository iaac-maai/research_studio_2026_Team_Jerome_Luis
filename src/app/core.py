"""Class demo logic without the web page: consent, the pipeline with bank-card measurement, the live wall, the tunnel
link, the QR. Specs: spec/features/class_demo.md, spec/features/app_measure.md (Luis's measurement, folded in, D46).

Without a bank card in the photo the result is the crack statement alone. With a card, the U-Net crack is also measured
in mm (src/measure/, D41, D42) and the camera tilt is reported. A measurement, never a safety statement.
"""

from __future__ import annotations

import hmac
import re
import io
import threading
from collections import Counter, deque
from dataclasses import dataclass, field, replace

import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage

from measure import card as card_mod
from measure import cracks as cracks_mod
from measure.analyse import reference_mask
from measure.crack import BACKGROUND_PX, CrackMeasurement, measure, segment
from measure.reference import from_rectangle
from quality.gate import check
from quality import scene as scene_mod
from triage.red_flags import flags_of
from segmentation.decide import CRACK, LOW_THRESHOLD, NO_CRACK, PIXEL_THRESHOLD, UNSURE, Decision, decide
from segmentation.predict import WORK_SIZE, draw_overlay, probability, working_image
from triage.element_rule import ElementAnswer
from triage.matrix import (BAND_NAMES, ELEMENTS, MODES, PATTERN_NAMES, PLACE_KEYS, ROLE, ROLE_NAMES,
                           Result as LevelResult, assess, location_with_answers, width_band)
from triage.two_risks import risks
from triage.pattern_rules import PatternSuggestion, suggest

MAX_BYTES = 10 * 1024 * 1024
WALL_SIZE = 200  # results kept in memory; raised from 40 so new test cases never push out older ones (D79)
WALL_THUMB = 480
WALL_LARGE = 1400  # px, long side of the copy shown on a result's own page (added in the copy)
STATEMENTS = ("Crack found", "No crack found", "Not sure yet", "Retake")
NOT_A_SAFETY_CHECK = "This is not a safety check. An expert confirms every crack that matters."
Image.MAX_IMAGE_PIXELS = 60_000_000

CARD_PAD = 0.015  # share of the photo's long side around the card that is not crack (its edges look like one)
UNET_GROW = 3  # px the U-Net's crack area is widened by before the classical edges are taken inside it
LINE_FIELDS = ("length_main_mm", "length_total_mm", "n_branches", "n_pieces", "angle_to_vertical_deg", "straightness",
               "coherence", "n_loops", "branch_ratio", "skeleton_px", "main_path_px",
               "branch_paths_px")  # taken from the U-Net line
MEASURE_VERSION = "app-measure-0.3 (illustrative thresholds)"
# Position on the element -> the risk matrix's location (D53); not known from the photos yet, so 'unknown'
POSITIONS = {"unknown": "unknown", "joint": "end_zone", "end_zone": "end_zone", "middle": "middle"}
POSITION_NAMES = {"unknown": "not known (counts as an end zone)", "joint": "at a beam-column joint",
                  "end_zone": "near a support or joint (end zone)", "middle": "in the middle of the element"}
WAITING = "Category: send the photo of the whole element to get one."
# The wall sorts by risk, highest first (D78). Not sure yet sits by Category 3: both go to an expert (rule 4).
RISK_TABS = ("Category 3", "Not sure yet", "Category 2", "Category 1")
WAITING_SHORT = "Waiting for photo 2"


def risk_group(stats: dict) -> str | None:
    """The wall tab a shared result belongs to (D78): its level from the written risk matrix. A crack without a
    level yet (no photo of the element) or a model unsure is Not sure yet: doubt goes to a person (rule 2), never to
    a lower tab. A retake, or a photo without a crack, has no risk level: not on the risk tabs."""
    level = (stats.get("triage") or {}).get("level")
    if level in RISK_TABS:
        return level
    if level is None and stats.get("statement") in ("Crack found", "Not sure yet"):
        return "Not sure yet"
    return None
AUTO_SOURCE = "automatic: element model, written type rules and the written risk matrix (D55)"
WHITE, BLACK = (255, 255, 255), (11, 11, 11)


class ConsentMissing(Exception):
    pass


class PhotoRejected(Exception):
    pass


@dataclass
class MeasuredResult:
    statement: str  # Retake, Crack found, No crack found or Not sure yet: the original's statements only
    reason: str
    confidence: float | None
    overlay: Image.Image
    decision: Decision | None = None
    card: card_mod.CardDetection | None = None  # None: no bank card found, the result is the original's
    crack: CrackMeasurement | None = None
    measure_note: str | None = None  # why there is no width, when a card is there
    warnings: list[str] = field(default_factory=list)
    element: ElementAnswer | None = None  # from the element photo (D53); None: no element photo
    triage: dict | None = None  # the matrix's inputs and level, given automatically after the element photo (D55)
    wall_number: int | None = None  # the result's number on the live wall, when shared
    scene: scene_mod.SceneAnswer | None = None  # close-up check of the crack photo (D54)
    test: bool = False  # a simulated resident (test inbox, D59): marked TEST everywhere
    real_photos: bool = False  # a simulated resident sending real photos (D113): no width guessed from photo 2
    on_element: object | None = None  # photo 2: the crack's place and extent on the element (D61)
    spalling: bool | None = None  # photo 2: spalling or exposed bars seen (D61); None: not known
    spalling_p: float | None = None
    estimate: dict | None = None  # TEST cases only: width and length estimated from photo 2 (D62), never measured
    pixel_shape: dict | None = None  # crack shape read in the photo's pixels, without a bank card (D65)
    location: dict | None = None  # where on the element, from the two photos linked (D66); None: no element photo
    location_preview: Image.Image | None = field(default=None, repr=False)  # element photo with the link; not shared
    link_grey: np.ndarray | None = field(default=None, repr=False)  # the crack photo, small and grey, in memory only
    link_line_px: np.ndarray | None = field(default=None, repr=False)  # its crack line in link_grey pixels
    link_card: tuple | None = field(default=None, repr=False)  # the card: corners in link_grey pixels, its look (D67)
    link_card_size: float | None = None  # the card's long side / the crack photo's long side
    link_crack_element: np.ndarray | None = field(default=None, repr=False)  # crack line in the element photo (D66)
    anomaly: dict | None = field(default=None, repr=False)  # the autoencoder's heatmap and other defects (D89), shown only
    link_map: tuple | None = field(default=None, repr=False)  # the link itself (locate.Location.link_map, D75)
    link_network_px: list | None = field(default=None, repr=False)  # every branch of photo 1's crack, link_grey px (D75)
    link_width_px: tuple | None = field(default=None, repr=False)  # photo 1's crack width max, median (link_grey px)
    parts: dict | None = None  # which part the crack lies on, from SAM 3.1 (D70); None: no SAM or no element photo
    parts_preview: Image.Image | None = field(default=None, repr=False)  # element photo with SAM's masks; not shared
    views: dict = field(default_factory=dict, repr=False)  # name -> picture: heatmaps, enhanced view (D81)
    parts_things: list | None = field(default=None, repr=False)  # SAM's masks, in memory only (D74)
    photo: Image.Image | None = field(default=None, repr=False)  # photo 1 upright, for the crack viewer (D83); memory only
    pixel_crack: CrackMeasurement | None = field(default=None, repr=False)  # the crack in pixels, no card (D83)
    kinematics: list | None = field(default=None, repr=False)  # opening and sliding per crack (D99), shown only
    growth: dict | None = None  # the change since an earlier photo of the same crack (D99), shown only
    broken_edge: bool = False  # D290: the crack goes through a place where its own edges broke off
    small_loss: bool = False  # D277: no crack, only small patches of lost coat, in mm from the card
    steel_apart: bool = False  # D264: steel on the photo, but the measured cracks do not touch it
    exposed_steel: dict | None = None  # possible exposed steel on the close-up (D107); None: not checked
    spalling_close: list | None = None  # spalled areas on the close-up (D111), found before the crack is measured
    spalling_element: bool | None = None  # photo 2: a spalled area (SAM 3.1) at the crack (D111); None: not checked
    steel_element: dict | None = None  # photo 2: exposed steel inside the element's outline (D112); None: not checked
    link_k: float = 1.0  # photo 1's full pixels -> link_grey pixels (D117)
    link_down: np.ndarray | None = field(default=None, repr=False)  # the true vertical in photo 2 (D117)
    scale_estimate: dict | None = None  # mm per pixel from a door in photo 2, an estimate (D116); None: none
    answers: dict = field(default_factory=dict)  # the resident's short answers (D120), training data
    tap: dict | None = None  # features of a recorded knock on the wall (D120), shown only
    corrections: list = field(default_factory=list)  # what the sender removed or added in the viewer (D119)
    previous: int | None = None  # the wall number of an earlier photo of the same crack (D99, D122)
    received_at: float | None = None  # when the photo arrived (seconds), for the growth per day (D122)
    taken_at: str | None = None  # when the photo was taken, from its own record (expert's map)
    place: dict | None = None  # where, only when the resident shares it: {lat, lon, source, accuracy_m}
    seismic: dict | None = None  # D215: the earthquake at the place and date, from GEM and USGS; context only

    @property
    def measured(self) -> bool:
        return self.crack is not None and self.measure_note is None and self.crack.matrix_input() is not None

    def band(self) -> str | None:
        if not self.measured:
            return None
        m = self.crack.matrix_input()
        return BAND_NAMES[width_band(m["width_mm"] + m["width_uncertainty_mm"])]

    def pattern(self, element=None, at_joint=None, exposed_steel=None, rust_stain=False) -> PatternSuggestion | None:
        """Draft rules (D43); never asked of the resident (D25). The crack's shape from photo 1 when measured there,
        else read in photo 1's pixels without a card (D65), else from photo 2 (D62: the same crack on the element)."""
        if self.crack is not None and self.crack.found:
            shape = self.crack.to_dict()["shape"]
        elif self.pixel_shape is not None:
            shape = self.pixel_shape  # no card: angles and ratios read in the photo (D65)
        elif self.on_element is not None and getattr(self.on_element, "shape", None):
            shape = self.on_element.shape
        else:
            return None
        angle, source = axis_angle(self.location, element)
        if angle is not None:  # the element's own edges (D66), else the room's true vertical (D69)
            shape = {**shape, "angle_to_vertical_deg": round(angle, 1), "angle_source": source}
        if self.broken_edge and shape:
            shape = {**shape, "broken_edge": True}  # D290: its loops and branches are not proof of a network
        return suggest(shape, element, at_joint=at_joint, exposed_steel=exposed_steel, rust_stain=rust_stain)

    def to_dict(self) -> dict:
        return {"version": MEASURE_VERSION, "test": self.test, "statement": self.statement, "reason": self.reason,
                "confidence": None if self.confidence is None else round(self.confidence, 3),
                "card": None if self.card is None else self.card.to_dict(),
                "measured": self.measured, "measure_note": self.measure_note, "warnings": self.warnings,
                "crack": None if self.crack is None else self.crack.to_dict(),
                "shape_in_pixels": self.pixel_shape,
                "width_band_of_upper_end": self.band(),
                "element": None if self.element is None else element_dict(self.element),
                "pattern_suggestion": _suggestion_dict(self.suggested_pattern()),
                "triage": self.triage,
                "location": self.location,
                "parts": self.parts,
                "scene": None if self.scene is None else self.scene.to_dict(),
                "growth": self.growth,
                "spalling_on_close_up": None if self.spalling_close is None else {
                    "seen": bool(self.spalling_close), "areas": len(self.spalling_close),
                    "share": round(sum(f["share"] for f in self.spalling_close), 4)},
                "spalling_on_element_photo": self.spalling_element,
                "exposed_steel_on_element_photo": None if self.steel_element is None else {
                    k: self.steel_element.get(k) for k in ("seen", "score", "prompt")},
                "received_at": self.received_at,
                "taken_at": self.taken_at,
                "place": self.place,
                "seismic": self.seismic,
                "exposed_steel": None if self.exposed_steel is None else {
                    **{k: self.exposed_steel.get(k) for k in ("seen", "score", "prompt")},
                    "causes": [{"kind": c["kind"], "score": c["score"]} for c in self.exposed_steel.get("causes") or []]},
                "scale_estimate": None if self.scale_estimate is None else {
                    k: v for k, v in self.scale_estimate.items() if k != "door"},
                "answers": self.answers or None,
                "advice": told(self) or None,  # D142: the same steps as on the resident's phone
                "tap": self.tap,
                "corrections": self.corrections or None,
                "kinematics": None if not self.kinematics else [None if k is None else k.to_dict() for k in self.kinematics],
                "estimate": self.estimate,
                "photo2": None if self.on_element is None and self.spalling is None else {
                    "crack_on_element": None if self.on_element is None else self.on_element.to_dict(),
                    "spalling_seen": self.spalling,
                    "spalling_probability": None if self.spalling_p is None else round(self.spalling_p, 3)},
                "note": "Measurement only, never a safety statement. Thresholds illustrative until calibrated."}

    def suggested_pattern(self) -> PatternSuggestion | None:
        """The written rules' type for the model's element (D43, D53); a suggestion, never a level by itself."""
        from element.predict import matrix_element
        steel = bool((self.exposed_steel or {}).get("seen"))  # D107: exposed steel on the close-up
        steel = steel or bool((self.steel_element or {}).get("seen"))  # D112: or on the element photo
        # D223: spalling alone (often damp or peeling paint) does not make the type; it raises S in the score
        return self.pattern(matrix_element(self.element), exposed_steel=steel or None)


def _full_mask(prob: np.ndarray, keep: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """The U-Net map and the kept groups, scaled from the working size to the full photo. Since D91 the kept groups
    include fainter pixels joined to a confident crack (hysteresis), so the low threshold applies here too."""
    p = np.asarray(Image.fromarray(prob.astype(np.float32), "F").resize(size, Image.BILINEAR))
    k = np.asarray(Image.fromarray(keep.astype(np.uint8) * 255).resize(size, Image.BILINEAR)) > 0
    return (p > LOW_THRESHOLD) & k


CARD_SHARE = 0.2  # D267: the card's diagonal / the photo's long side on the close-ups the crack model is used to
CLOSER_MAX = 2.0  # at most this many times the usual working size (illustrative)


def closer_side(corners_px, size: tuple[int, int]) -> int:
    """D267: the long side at which the crack model reads a photo with a card. The card tells how far away the photo was
    taken: the farther, the larger the photo is read, so a thin crack is as wide for the model as on a close-up."""
    q = np.asarray(corners_px, float)
    share = float(np.linalg.norm(q[2] - q[0])) / max(size)
    return int(round(WORK_SIZE * min(CLOSER_MAX, max(1.0, CARD_SHARE / max(share, 1e-6)))))


def _check_spalling_on(full: Image.Image, card, readable) -> list | None:
    """D268: the damaged areas on the element the card lies on; None when SAM 3.1 is not on this laptop or fails."""
    try:
        from anomaly import spalling_sam
        return spalling_sam.find_on(full, None if card is None else card.corners_px, readable)
    except Exception:  # noqa: BLE001  never stops the answer
        return None


def crack_line_mask(full: Image.Image, prob: np.ndarray, keep: np.ndarray, cut: np.ndarray | None = None,
                    readable=None) -> np.ndarray:
    """Where the crack runs, full size: the crack model's crack, extended by SAM 3.1's connected lines (D91), never
    inside a spalled area (cut, working size, D111)."""
    from segmentation.sam_extend import extended
    unet = _full_mask(prob, keep, full.size)
    out = extended(full, unet)
    added = out & ~unet  # D114: SAM may add a whole broken patch; it adds lines only, never areas
    if added.any():
        r = max(1, round(EXTEND_LINE_SHARE * max(full.size)))
        area = ndimage.binary_dilation(ndimage.binary_erosion(added, iterations=r), iterations=r + 1)
        out &= ~(area & added)
    if cut is not None and cut.any():
        out &= ~(np.asarray(Image.fromarray(cut.astype(np.uint8) * 255).resize(full.size, Image.NEAREST)) > 0)
    if readable is not None and readable.joints.any():  # D267: nor SAM's lines in the joints
        from quality.element_mask import without_joints
        size = (prob.shape[1], prob.shape[0])
        small = np.asarray(Image.fromarray(out.astype(np.uint8) * 255).resize(size, Image.BILINEAR)) > 0
        gone = small & ~without_joints(small, readable.joints)
        if gone.any():
            out &= ~(np.asarray(Image.fromarray(gone.astype(np.uint8) * 255).resize(full.size, Image.NEAREST)) > 0)
    return out


def pixel_line(full: Image.Image, prob: np.ndarray, keep: np.ndarray,
               cut: np.ndarray | None = None, readable=None) -> CrackMeasurement | None:
    """The U-Net's crack line measured in the photo's pixels (no millimetres), with the same code as with a card."""
    line = crack_line_mask(full, prob, keep, cut, readable)
    if not line.any():
        return None
    grey = np.asarray(full.convert("L"), dtype=float)
    m = cracks_mod.measure_all(line, lambda g: measure(grey, g, lambda p: np.asarray(p, dtype=float),
                                                        scaled=False))  # D88; D249: no card, no edge rule
    return m if m.found else None


def pixel_shape(m: CrackMeasurement | None) -> dict | None:
    """The crack's shape without a bank card (D65). Angles and ratios only; the angle is the photo's, not the wall's."""
    if m is None:
        return None
    shape = m.to_dict()["shape"]
    if any(shape[k] is None for k in ("angle_to_vertical_deg", "straightness", "coherence", "branch_ratio")):
        return None
    return {**shape, "source": "read in the photo's pixels, no bank card: phone tilt unknown"}


def axis_angle(location: dict | None, element: str | None) -> tuple[float | None, str | None]:
    """The angle the type rules read 'to vertical' (D43): against a column's or beam's own edges in the element
    photo (D66), else against the room's true vertical there (D69); (None, None) when neither was read."""
    if not location:
        return None, None
    if element in ("column", "beam") and location.get("crack_to_axis_deg") is not None:
        a = float(location["crack_to_axis_deg"])
        return (a if element == "column" else 90.0 - a), "against the element's edges in the element photo"
    if location.get("crack_to_vertical_deg") is not None:
        return float(location["crack_to_vertical_deg"]), "against the room's vertical lines in the element photo"
    return None, None


def _keep_for_link(r: MeasuredResult, full: Image.Image, line_px: np.ndarray | None, mask: np.ndarray | None = None,
                   width_px: tuple | None = None, paths: list | None = None) -> None:
    """A small grey copy of the crack photo and its crack line, kept in memory to link the element photo (D66); also
    every branch of the crack (mask: the crack model's, working size) and its width in the photo's pixels (D75)."""
    from element.locate import card_patch, card_view, to_link_size
    from element.photo2 import MIN_BRANCH_SHARE, trace_network
    r.link_grey, k = to_link_size(np.asarray(full.convert("L")))
    r.link_k = k
    r.link_line_px = None if line_px is None else np.asarray(line_px, dtype=float) * k
    paths = [np.asarray(p, float) for p in (paths or []) if p is not None and len(p) >= 2]
    if paths:  # every branch of every traced crack, as measured (D88, D92): the element photo shows them all
        r.link_network_px = [p * k for p in paths]
    elif mask is not None and mask.any():
        to_full = full.width / mask.shape[1]  # working size -> full photo (padding is at the right and bottom only)
        r.link_network_px = [b * to_full * k for b in trace_network(mask, MIN_BRANCH_SHARE * max(mask.shape))]
    if width_px is not None and width_px[0] is not None:
        r.link_width_px = (float(width_px[0]) * k, float(width_px[1] or width_px[0]) * k)
    if r.card is not None:  # the bridge to the element photo, where the crack itself may be too thin to see (D67)
        patch, q = card_patch(np.asarray(full), r.card.corners_px)
        r.link_card = (q * k, patch, card_view(np.asarray(full), q))
        r.link_card_size = float(np.linalg.norm(q[1] - q[0])) / max(full.size)


def _draw_card_and_widest(overlay: Image.Image, scale: float, card, crack, full: Image.Image | None = None
                          ) -> Image.Image:
    """The card outline in white, and a white ring at the widest point, on the photo part of the overlay."""
    out = overlay.copy()
    draw = ImageDraw.Draw(out)
    lw = max(2, out.width // 300)
    pts = [tuple(map(float, p * scale)) for p in card.corners_px]
    draw.line(pts + pts[:1], fill=BLACK, width=lw + 2, joint="curve")
    draw.line(pts + pts[:1], fill=WHITE, width=lw, joint="curve")
    if crack is not None and crack.widest_point_px is not None:
        x, y = (float(v) * scale for v in crack.widest_point_px)
        r = max(8, out.width // 60)
        draw.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], outline=BLACK, width=lw + 2)
        draw.ellipse([x - r, y - r, x + r, y + r], outline=WHITE, width=lw)
    if crack is not None and crack.found and crack.width_max_mm is not None:  # the numbers on the photo (D80)
        from app.annotate import draw_measurements
        info = out.info
        h = info.get("photo_height") or out.height
        photo = draw_measurements(out.crop((0, 0, out.width, h)), scale, crack, card.corners_px, full)
        out.paste(photo, (0, 0))
        out.info = info
    return out


STEEL_NO_CRACK = ("No crack line found, but exposed steel on the photo (SAM 3.1): the concrete cover is gone. "
                  "Exposed steel is Category 3 with the element photo (D112); an expert confirms it.")
STEEL_APART_NOTE = "Exposed steel is on the photo too: only the cracks that do not touch it are measured."  # D264
STEEL_NOTE = ("Exposed steel on the photo (SAM 3.1): Category 3 with the element photo (D112), whatever the crack looks "
              "like; the traced lines may follow the steel, so their widths are not used.")


EDGE_ONLY = ("The lines found are the edges of a patch where paint or plaster came off, not a crack: no width is read. "
             "An expert looks whether it is only paint or a piece of the wall (D233).")
SPALL_NOTE = ("Spalling on the photo (SAM 3.1): a piece of plaster or concrete has broken away. The crack is not "
              "traced or measured inside it; an expert should look.")
SPALL_ONLY = ("Spalling on the photo (SAM 3.1): a piece of plaster or concrete has broken away, and the line the crack "
              "model marked lies inside it, so no crack width is given. An expert should look.")
EXTEND_LINE_SHARE = 0.008  # D114: what SAM adds wider than 1.6 % of the long side is an area, not a crack line
SPALL_CUT_SHARE = 0.025  # D114: the spall's outline grown by 2.5 % of the long side, so its rim is not drawn as a crack


def _check_spalling(full: Image.Image, prob: np.ndarray, d: Decision, card) -> list | None:
    """Spalled areas on the close-up (D93, D111), looked for before the crack is measured; None when SAM 3.1 is not on
    this laptop or fails (never stops the answer)."""
    try:
        from anomaly import spalling_sam
        crack = _full_mask(prob, d.mask, full.size) if d.mask is not None and d.mask.any() else None
        exclude = (reference_mask((full.height, full.width), card.corners_px, CARD_PAD * max(full.size))
                   if card is not None else None)
        return spalling_sam.find(full, crack, exclude)
    except Exception:  # noqa: BLE001
        return None


EIGHT_CONN = np.ones((3, 3), dtype=bool)
EDGE_PATCH_LABEL = "Missing paint or plaster (its edge, unverified)"
EDGE_MIN_SHARE = 0.01  # D236: of the photo: smaller patches are not shown (illustrative)
EDGE_CLOSE_SHARE = 0.04  # D236: of the photo's long side: gaps this small in an edge line are closed to find the patch
EDGE_BAND_SHARE = 0.006  # D236: an edge that does not close is shown as a band this wide on each side


def edge_patches(edge_lines: list) -> list:
    """D236: the edges of paint or plaster loss (D233) as outlines to draw dotted, like a spall. All edges together,
    their gaps closed: an edge that closes (or nearly) shows the patch inside it, one that does not a band along it.
    Only patches of at least EDGE_MIN_SHARE of the photo are shown; small bits (a finger's edge, a speck) are not.
    Shown only, unverified."""
    import cv2
    lines = np.logical_or.reduce(edge_lines)
    h, w = lines.shape
    side = max(h, w)
    closed = ndimage.binary_fill_holes(ndimage.binary_closing(
        np.pad(lines, 1), structure=EIGHT_CONN, iterations=max(2, round(EDGE_CLOSE_SHARE * side))))[1:-1, 1:-1]
    band = ndimage.binary_dilation(lines, iterations=max(2, round(EDGE_BAND_SHARE * side)))
    labels, n = ndimage.label(closed | band)
    out = []
    for k in range(1, n + 1):
        area = labels == k
        if area.mean() < EDGE_MIN_SHARE:
            continue
        cs, _ = cv2.findContours(area.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cs:
            continue
        c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 3.0, True).reshape(-1, 2)
        if len(c) < 3:
            continue
        ys, xs = np.nonzero(area)
        out.append({"kind": "spalling", "label": EDGE_PATCH_LABEL, "share": round(float(area.mean()), 4),
                    "centre": [round(float(xs.mean()) / w, 5), round(float(ys.mean()) / h, 5)],
                    "outline": [[round(float(x) / w, 5), round(float(y) / h, 5)] for x, y in c],
                    "score": None, "delta_e": None, "elongation": None, "darker": None, "edge": True})
    return out


def _spall_mask(spall: list, w: int, h: int) -> np.ndarray:
    """The spalled areas at the working size, grown a little: the crack is cut out of them (D111)."""
    import cv2
    m = np.zeros((h, w), np.uint8)
    for f in spall:
        cv2.fillPoly(m, [np.round(np.asarray(f["outline"], float) * (w, h)).astype(np.int32)], 1)
    return ndimage.binary_dilation(m > 0, iterations=max(1, round(SPALL_CUT_SHARE * max(w, h))))


RIM_REACH, RIM_LONGEST = 0.01, 0.03  # D277, of the long side: how near a patch, and how short, a piece of its rim is


def without_rim(lines: np.ndarray, patch: np.ndarray) -> np.ndarray:
    """D277: the short pieces left right beside a patch that came off are its rim, not cracks. A longer line that starts
    at the patch stays whole."""
    side = max(lines.shape)
    labels, n = ndimage.label(lines, structure=np.ones((3, 3), bool))
    near = ndimage.binary_dilation(patch, iterations=max(1, round(RIM_REACH * side)))
    out = lines.copy()
    for i, box in enumerate(ndimage.find_objects(labels), start=1):
        piece = labels[box] == i
        if max(piece.shape) <= RIM_LONGEST * side and (near[box] & piece).any():
            out[box][piece] = False
    return out


SMALL_LOSS_MM = 250.0  # D277: the longest side of a small patch of lost coat, illustrative until calibrated
SMALL_LOSS_MM2 = 30000.0  # all the patches together, about half a sheet of A4


def small_loss(spall: list | None, card, size: tuple[int, int]) -> bool:
    """D277: every patch on the photo is small, in millimetres from the bank card. Without a readable card: not known,
    so not small (rule 2)."""
    if not spall or card is None or card.status == "retake":
        return False
    import cv2
    to_mm = from_rectangle(card.corners_px, card_mod.CARD_MM, "bank card", long_first=card.long_first).to_mm
    total = 0.0
    for f in spall:
        o = to_mm(np.asarray(f["outline"], float) * size).astype(np.float32)
        total += float(cv2.contourArea(o))
        if max(cv2.minAreaRect(o)[1]) > SMALL_LOSS_MM or total > SMALL_LOSS_MM2:
            return False
    return True


STEEL_ON_SHARE = 0.4  # D276: a post or a cable at the element's side reached 0.37 in it on two field photos, a real bar 1.0 (illustrative)


def steel_on_element(steel: dict | None, readable, w: int, h: int, share: float = STEEL_ON_SHARE) -> dict | None:
    """D267: bars, cables or a fence behind the element the card lies on are not its steel. Only when that element was
    outlined; a mark that lies on it for a good part stays."""
    if not steel or not steel.get("seen") or not steel.get("defects") or getattr(readable, "element", None) is None:
        return steel
    import cv2
    kept = []
    for f in steel["defects"]:
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.round(np.asarray(f["outline"], float) * (w, h)).astype(np.int32)], 1)
        if (m > 0).sum() == 0 or (readable.element & (m > 0)).sum() >= share * (m > 0).sum():
            kept.append(f)
    if len(kept) == len(steel["defects"]):
        return steel
    return {**steel, "seen": bool(kept), "defects": kept}


def away_from_steel(mask: np.ndarray, steel: dict, w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    """D264: (the crack model's lines that do not touch the steel, the steel's area grown a little). A line that touches
    it may follow the bar or the broken concrete on it, so all of that line goes. Many bars are a net through the whole
    element: then no line counts as away from them."""
    if steel.get("prompt") == "many bars" or not steel.get("defects"):
        return np.zeros_like(mask), np.zeros_like(mask)
    area = _spall_mask(steel["defects"], w, h)
    labels, _ = ndimage.label(mask, structure=np.ones((3, 3)))
    touching = np.unique(labels[area & mask])
    return mask & ~np.isin(labels, touching[touching > 0]), area


def _traced_mask(traced, w: int, h: int, fallback: np.ndarray) -> np.ndarray:
    """The red layer: exactly the cracks that are traced and measured (D111), at the working size, so the red marking and
    the drawn crack lines are the same cracks; the crack model's own groups when nothing was traced."""
    parts = [p.mask for p in (getattr(traced, "cracks", None) or [traced]) if p is not None and p.mask is not None]
    if not parts:
        return fallback
    full = np.logical_or.reduce([m for m in parts if m.shape == parts[0].shape])
    return np.asarray(Image.fromarray(full.astype(np.uint8) * 255).resize((w, h), Image.NEAREST)) > 0


def _check_steel(full: Image.Image) -> dict | None:
    """Exposed steel on the close-up (D107); None when SAM 3.1 is not on this laptop or fails (never stops the answer)."""
    try:
        from element.steel import find
        return find(full)
    except Exception:  # noqa: BLE001
        return None


def _steel_defects(r: MeasuredResult) -> None:
    """The steel's outline as a defect layer in the crack viewer (D107), beside the autoencoder's (D89), and the
    possible causes before the crack: water, roots, pipes (D115)."""
    st = r.exposed_steel or {}
    extra = (st.get("defects") or []) if st.get("seen") else []
    for c in st.get("causes") or []:
        extra += c.get("outlines") or []
    if extra:
        if r.anomaly is None:
            r.anomaly = {"score": None, "defects": [], "heat_png": None, "version": None}
        r.anomaly["defects"] = extra + r.anomaly["defects"]


def told(r: MeasuredResult) -> list[str]:
    """What the resident reads under "What to do now" (D121), the same list for the expert's wall (D142)."""
    from element.predict import matrix_element
    from triage.advice import advice
    if r.statement not in ("Crack found", "Not sure yet") and not flags_of(r.answers):  # D216: red flags always
        return []
    t = r.triage or {}
    el = t.get("element") or (matrix_element(r.element) if r.element is not None else None)
    return advice(t.get("level"), steel=steel_seen(r), causes=tuple(causes_seen(r)), element=el, answers=r.answers)


def causes_seen(r: MeasuredResult) -> list[str]:
    """The possible causes before the crack on the close-up (D115): 'roots', 'pipe'."""
    return [c["kind"] for c in (r.exposed_steel or {}).get("causes") or []]


def seismic_of(result: MeasuredResult) -> dict | None:
    """D215: the earthquake at the shared place and the photo's date (hazard, the event, aftershocks, history), looked
    up once per result. None without a shared place, or when SECOND_LOOK_NO_SEISMIC is set (the tests: no network).
    Context only: it may raise the risk in the next earthquake, never the level (rule 8)."""
    import os
    if result.seismic is not None or not result.place or os.environ.get("SECOND_LOOK_NO_SEISMIC"):
        return result.seismic
    from datetime import datetime, timezone
    from mcp_osm.seismic import context
    if result.taken_at:  # the photo's own date, else when it arrived, else today
        when = result.taken_at[:10]
    elif result.received_at:
        when = datetime.fromtimestamp(result.received_at, timezone.utc).strftime("%Y-%m-%d")
    else:
        when = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    result.seismic = context(result.place.get("lat"), result.place.get("lon"), when)
    return result.seismic


def red_flag_first(result: MeasuredResult, wall: Wall | None = None) -> LevelResult | None:
    """D216: a red flag the resident tapped before the photo is Category 3 at once, whatever the photo shows (even a
    Retake or no crack), with what to do now in its reason. None when no red flag was tapped."""
    flags = flags_of(result.answers)
    if not flags or (result.triage or {}).get("red_flag_first"):
        return None
    level = assess("none", "unknown", float("nan"), float("nan"), False, red_flags=flags)
    result.triage = {"source": "written rule: red flags (D216)", "element": None, "element_name": None,
                     "element_probability": None, "position": "unknown", "position_name": POSITION_NAMES["unknown"],
                     "position_reason": None, "pattern": None, "pattern_name": None, "pattern_suggested": None,
                     "confidence": None, "level": level.level, "reason": level.reason, "why": level.reason,
                     "engineer_review": level.engineer_review, "next_step": level.next_step, "red_flag_first": True,
                     "red_flags": list(flags),
                     "risks": risks(level.level, None, None, (result.answers or {}).get("building"),
                                    seismic_of(result))}
    if wall is not None and result.wall_number is not None:
        wall.update(result.wall_number, result.to_dict())
    return level


def steel_first(result: MeasuredResult, wall: Wall | None = None) -> LevelResult | None:
    """D112, D115: exposed steel on the close-up gives Category 3 at once, already before photo 2, whatever the crack
    looks like (the written rule in src/triage/matrix.py). None when no steel is seen."""
    if not steel_seen(result) or result.statement not in ("Crack found", "Not sure yet") or result.triage:
        return None
    level = assess("none", "unknown", float("nan"), float("nan"), True, exposed_steel=True)  # D112
    result.triage = {"source": "written rule: exposed steel (D112)", "element": None, "element_name": None,
                     "element_probability": None, "position": "unknown", "position_name": POSITION_NAMES["unknown"],
                     "position_reason": None, "pattern": "spalling_exposed_bar",
                     "pattern_name": PATTERN_NAMES.get("spalling_exposed_bar"), "pattern_suggested": None,
                     "confidence": None, "level": level.level, "reason": level.reason,
                     "why": "SAM 3.1 sees possible exposed steel on the close-up.",
                     "engineer_review": level.engineer_review, "next_step": level.next_step, "steel_first": True,
                     "risks": risks(level.level, "spalling_exposed_bar", None,
                                    (result.answers or {}).get("building"), seismic_of(result))}  # D165, D215
    if wall is not None and result.wall_number is not None:
        wall.update(result.wall_number, result.to_dict())
    return level


def _add_kinematics(r: MeasuredResult) -> None:
    """Opening and sliding of every traced crack (D99): the method of [48] used in the reference thesis [46], read on
    the crack's measured edges. In mm with a bank card that measured the width, else in pixels. Shown only."""
    if (r.exposed_steel or {}).get("seen") and not r.steel_apart:  # D107: the lines may follow the steel, not a crack's two faces
        return
    try:
        from measure.kinematics import for_crack
        traced = r.crack if (r.crack is not None and r.crack.found) else r.pixel_crack
        if traced is None:
            return
        parts = [p for p in (getattr(traced, "cracks", None) or [traced]) if p is not None]
        ks = [for_crack(p, r.measured) for p in parts]  # one per crack, in the viewer's order (None: not read)
        r.kinematics = ks if any(k is not None for k in ks) else None
    except Exception as e:  # noqa: BLE001  shown only: never stops the answer
        r.warnings.append(f"Opening and sliding not read ({type(e).__name__}).")


def _add_anomaly(r: MeasuredResult, full: Image.Image, prob: np.ndarray, d: Decision, card, spall=None) -> None:
    """What looks different from sound concrete (D89): heatmap, score and other defects, separate from the traced
    cracks and the card. Shown only, never a level; skipped quietly when the autoencoder is not installed."""
    try:
        from anomaly.predict import analyse_photo
        crack = _full_mask(prob, d.mask, full.size) if d.mask is not None and d.mask.any() else None
        exclude = (reference_mask((full.height, full.width), card.corners_px, CARD_PAD * max(full.size))
                   if card is not None else None)
        r.anomaly = analyse_photo(full, crack, exclude)
    except Exception as e:  # never stops the crack answer
        r.warnings.append(f"Unusual-surface check not run ({type(e).__name__}).")
    try:  # possible spalling or missing plaster, from SAM 3.1 and written rules (D93): unverified, shown only
        from anomaly import spalling_sam
        traced = getattr(r, "crack", None) or getattr(r, "pixel_crack", None)
        parts = [p.mask for p in (getattr(traced, "cracks", None) or [traced]) if p is not None and p.mask is not None]
        lines = np.logical_or.reduce(parts) if parts and all(p.shape == parts[0].shape for p in parts) else crack
        exclude = (reference_mask((full.height, full.width), card.corners_px, CARD_PAD * max(full.size))
                   if card is not None else None)
        if spall is None:  # D111: usually found already, before the crack was measured
            spall = spalling_sam.find(full, lines, exclude)
        if spall:
            if r.anomaly is None:
                r.anomaly = {"score": None, "defects": [], "heat_png": None, "version": None}
            r.anomaly["defects"] = spall + r.anomaly["defects"]
    except Exception as e:
        r.warnings.append(f"Spalling check not run ({type(e).__name__}).")


def run_measured(photo: Image.Image, model, device: str = "cpu", scene_model=None,
                 card_placed: bool = False) -> MeasuredResult:
    """The original pipeline (quality gate, U-Net, written rule), plus the bank card when one is in the photo.
    With a scene model, a photo that is not a close-up is a Retake before the crack model looks at it (D54).
    The card is searched for only when the sender says one was placed (D56): never a card the app made up."""
    full = ImageOps.exif_transpose(photo).convert("RGB")
    img, (w, h) = working_image(full)
    work = img.crop((0, 0, w, h))
    gate = check(np.asarray(work.convert("L"), dtype=np.float64))  # as the original: the photo, not the padding
    problems = [f for f in gate.failed if f != "scale card not confirmed"]
    if problems:
        reason = f"The photo is {' and '.join(problems)}; please take it again."
        return MeasuredResult("Retake", reason, None, draw_overlay(work, np.zeros((h, w), bool), "Retake", reason))
    rgb = np.asarray(full)
    card = card_mod.find_card(rgb) if card_placed else None  # first: a found card shows the photo is a wall (D68)
    card_share = None if card is None else float(np.linalg.norm(np.ptp(np.asarray(card.corners_px), axis=0))) * 0.846 / max(full.size)
    # (a card's long side is 0.846 of its diagonal)
    scene = (scene_mod.check(scene_model, full, device, "crack", card is not None, card_share)
             if scene_model is not None else None)
    if scene is not None and not scene.ok:
        r = MeasuredResult("Retake", scene.reason, None, draw_overlay(work, np.zeros((h, w), bool), "Retake",
                                                                       scene.reason))
        r.scene = scene
        return r

    readable = None  # D267: the element the card lies on, the fence before it and the joints between its tiles
    if card is not None:
        from quality import element_mask
        side = closer_side(card.corners_px, full.size)
        if side > max(w, h):  # taken from farther away: the crack model looks at it larger
            img, (w, h) = working_image(full, side)
            work = img.crop((0, 0, w, h))
        centre_xy = tuple(np.mean(card.corners_px, axis=0) / np.array(full.size, float))
        readable = element_mask.find(full, (w, h), centre_xy)
    else:  # D276: a column in the middle of the photo is the element also without a card
        from quality import element_mask
        readable = element_mask.find(full, (w, h), None)
    prob = probability(model, img, device)[:h, :w]
    k = w / full.width  # full photo -> working size
    if card is not None:  # the card's edges are straight dark lines: never read them as the crack
        prob = np.where(reference_mask((h, w), card.corners_px * k, CARD_PAD * max(w, h)), 0.0, prob)
    from quality.not_wall import find as not_wall
    other = not_wall(full, (w, h))  # D125: roof tiles, windows, shutters, gutters, pipes: a crack is on the wall
    if readable is not None:
        other = readable.outside() if other is None else other | readable.outside()
    if other is not None and other.any():
        prob = np.where(other, 0.0, prob)
    if readable is not None:  # D267: lines that run in the joints between tiles are not cracks
        faint = prob > LOW_THRESHOLD
        prob = np.where(faint & ~element_mask.without_joints(faint, readable.joints), 0.0, prob)
    d = decide(prob, scale=max(w, h) / 416)
    line = f"{d.reason} Confidence {d.confidence:.0%}." if d.confidence else d.reason
    steel = _check_steel(full)  # D107: on every usable close-up, a crack line found or not
    steel = steel_on_element(steel, readable, w, h)
    seen_steel = bool((steel or {}).get("seen"))
    if scene is not None and scene.far and d.statement == NO_CRACK and card is None and not seen_steel:
        # D110 (D112: bare steel on a far photo is not a retake: it goes on to Category 3): a photo farther than a close-up with no crack line found: thin cracks do not show there, so a retake
        r = MeasuredResult("Retake", scene_mod.FAR_NO_CRACK, None,
                           draw_overlay(work, np.zeros((h, w), bool), "Retake", scene_mod.FAR_NO_CRACK))
        r.scene = scene
        return r
    if scene is not None and scene.far and d.statement in (CRACK, UNSURE):
        line += scene_mod.FAR_CRACK
    if card is not None or readable is not None:  # D268, D276: on the element, a crack line found or not
        spall = _check_spalling_on(full, card, readable)
    else:
        spall = _check_spalling(full, prob, d, card) if d.statement != NO_CRACK else None
        if not spall and scene is not None and scene.close_up < 0.5:  # D276: more than a close-up: the damage is all over it
            spall = _check_spalling_on(full, None, None)
    if d.statement != NO_CRACK:  # D113: wide areas of the crack model that are not a dark gap (no SAM needed)
        from anomaly.spalling_sam import wide_patches
        patches = wide_patches(np.asarray(work), d.mask)
        if patches:
            spall = (spall or []) + patches
    spall_only, cut = False, (other if other is not None and other.any() else None)  # D125: nor SAM's extension
    lips = None  # D288: where the crack's own edges broke off: the crack goes through, its width is not read there
    if spall and d.statement != NO_CRACK:
        from anomaly import crack_edges
        known = None if getattr(readable, "element", None) is None else readable.outside()
        to_mm = None
        if card is not None and card.status != "retake":
            full_mm = from_rectangle(card.corners_px, card_mod.CARD_MM, "bank card", long_first=card.long_first).to_mm
            to_mm = lambda p: full_mm(np.asarray(p, float) / k)  # noqa: E731
        spall, broken = crack_edges.split(spall, d.mask, known, to_mm)
        if broken:
            lips = _spall_mask(broken, w, h)
            through = crack_edges.joined(broken, d.mask, prob, np.asarray(work.convert("L"), float))
            d = replace(d, mask=d.mask | through)
            prob = np.where(through, np.maximum(prob, crack_edges.THROUGH), prob)
    else:
        broken = []
    if spall:  # D111: a spall is not a crack: the crack is traced and measured only outside it
        cut = _spall_mask(spall, w, h) | (cut if cut is not None else False)
        kept = without_rim(d.mask & ~cut, _spall_mask(spall, w, h))
        spall_only = not kept.any()
        d = replace(d, mask=kept, statement=NO_CRACK if spall_only else d.statement)
        prob = np.where(cut | (d.mask & ~kept) if spall_only else cut, 0.0, prob)
        line = SPALL_ONLY if spall_only else f"{line} {SPALL_NOTE}"
    if broken:  # D288: still broken-off material: the rules count it as before, so no level falls
        spall = (spall or []) + broken
    apart = False  # D264: cracks away from the steel are measured; only lines that touch it are left out
    if seen_steel and card is not None and d.statement != NO_CRACK:
        away, near_steel = away_from_steel(d.mask, steel, w, h)
        if away.any():
            apart, cut = True, near_steel | (cut if cut is not None else False)
            prob = np.where(near_steel | (d.mask & ~away), 0.0, prob)
            d = replace(d, mask=away)
            line += " " + STEEL_APART_NOTE
    if seen_steel and d.statement == NO_CRACK:  # bare steel is never "no crack found": a person decides (rule 2)
        line = STEEL_NO_CRACK if not spall_only else f"{SPALL_ONLY} {STEEL_NOTE}"
    elif seen_steel and card is None:  # with a card, the note comes as "Width not measured: ..."
        line += " " + STEEL_NOTE

    if card is None:  # exactly the original's answer
        if d.statement != NO_CRACK:
            line += (" Bank card not found: lay it flat next to the crack, all four corners in the photo, and make "
                     "sure it stands out from the wall." if card_placed else
                     " Width unknown: add a bank card (or the scale card) next to the crack.")
        r = MeasuredResult(d.statement, line, d.confidence, draw_overlay(work, d.mask, d.statement, line), d)
        r.scene = scene
        r.exposed_steel = steel
        r.spalling_close = spall
        if (seen_steel or spall_only) and d.statement == NO_CRACK:  # never "no crack found" on a spall (rule 2)
            r.statement = UNSURE
            r.overlay = draw_overlay(work, d.mask, UNSURE, line)
        if d.statement in (CRACK, UNSURE):  # the type needs no scale; the answer above stays the original's
            m = pixel_line(full, prob, d.mask, cut)
            r.pixel_shape = pixel_shape(m)
            r.photo, r.pixel_crack = full, m
            r.overlay = draw_overlay(work, _traced_mask(m, w, h, d.mask), r.statement, line)  # D111: as traced
            _keep_for_link(r, full, None if m is None else m.main_path_px, d.mask,
                           paths=None if m is None else m.branch_paths_px, width_px=
                           None if m is None else (m.width_max_mm, m.width_median_mm))  # pixels: no card
            r.views = _views(work, prob, k, None, False)
            _add_kinematics(r)
        _add_anomaly(r, full, prob, d, None, spall)
        _steel_defects(r)
        return r

    r = MeasuredResult(d.statement, line, d.confidence, work, d, card)
    r.steel_apart = apart
    edge_only = False  # D233: every line found is the edge of a patch of paint or plaster loss
    traced_line = None  # the full-size line the cracks are traced from (D111: the red layer shows exactly it)
    r.scene = scene
    r.exposed_steel = steel
    r.spalling_close = spall
    r.broken_edge = lips is not None  # D290: spalled or not, the crack goes through its own broken edge
    if (seen_steel or spall_only) and d.statement == NO_CRACK:
        r.statement = UNSURE
    if spall_only and not seen_steel:
        r.measure_note = SPALL_ONLY
        r.small_loss = small_loss(spall, card, full.size)  # D277
    if seen_steel and not apart:  # D107: no width from lines that may follow the steel
        r.measure_note = STEEL_NOTE
    elif card.status == "retake":
        r.measure_note = card.message
    elif card.status == "tilted":
        r.warnings.append(card.message)
    if d.statement in (CRACK, UNSURE) and r.measure_note is None:
        grey = np.asarray(full.convert("L"), dtype=float)
        exclude = reference_mask(grey.shape, card.corners_px, CARD_PAD * max(full.size))
        unet = crack_line_mask(full, prob, d.mask, cut, readable) & ~exclude
        traced_line = unet
        scale = from_rectangle(card.corners_px, card_mod.CARD_MM, "bank card, ISO/IEC 7810 ID-1, 85.60 x 53.98 mm",
                               long_first=card.long_first)
        centre = scale.to_mm(np.mean(card.corners_px, axis=0))[0]
        # Length and shape: the U-Net's crack line, which stays continuous on a faint crack.
        # Width: the U-Net's area is wider than the crack, so inside it the classical finder (dark line against its
        # background, src/measure/crack.py) gives the crack's edges; it may find a faint crack only in pieces, so
        # every piece along the line counts for the width, none of them for the length.
        # Every crack in the photo, not only the longest (D88): each is measured this way, and the level takes the
        # widest point over all of them (src/measure/cracks.py).
        found_edges = segment(grey, None, exclude, BACKGROUND_PX, None)
        from_area, edge_lines = [], []
        lips_full = None if lips is None else np.asarray(
            Image.fromarray(lips.astype(np.uint8) * 255).resize(full.size, Image.NEAREST)) > 0

        def one(line_mask):
            along = measure(grey, line_mask, scale.to_mm, scale.rel_uncertainty, centre)
            edges = found_edges & ndimage.binary_dilation(line_mask, iterations=UNET_GROW)
            if lips_full is not None and (edges & ~lips_full).any():
                edges &= ~lips_full  # D288: no width where the crack's edges are gone
            wide = measure(grey, edges, scale.to_mm, scale.rel_uncertainty, centre)
            if wide.edge_line or along.edge_line:  # D233: the edge of a patch of paint or plaster loss, not a crack
                edge_lines.append(line_mask)
                return replace(along, edge_line=True, width_max_mm=None)
            if along.found and wide.found and wide.width_max_mm is not None:
                out = replace(wide, **{k: getattr(along, k) for k in LINE_FIELDS})
                a, b = along.face_edges_px, wide.face_edges_px  # D259: the faces from the line that shows more of them
                out.face_edges_px = a if b is None or (a is not None and len(a) > len(b)) else b
                return out
            from_area.append(along.found)
            return along

        r.crack = cracks_mod.measure_all(unet, one)
        if edge_lines:  # D233: edges of paint or plaster loss are neither drawn nor counted as cracks
            traced_line = unet & ~np.logical_or.reduce(edge_lines)
            spall = (spall or []) + edge_patches(edge_lines)  # D236: shown as missing paint or plaster, dotted
            if not r.crack.found:
                r.statement, r.measure_note, edge_only = UNSURE, EDGE_ONLY, True
                r.finish_loss_only = True  # D235: no crack, only missing paint or plaster: Category 2 at most
        if any(from_area):
            r.warnings.append("Width from the U-Net's crack area, which is wider than the crack: the width may "
                              "be too large.")
        for f in r.crack.flags:
            if "retake closer" in f and r.measure_note is None:
                r.measure_note = f
            elif "retake closer" not in f:
                r.warnings.append(f)
        if r.crack.matrix_input() is None and r.measure_note is None:
            r.measure_note = "The width could not be read: go closer so the crack is at least 3 pixels wide."
        if r.measure_note is None and r.crack.matrix_input() is not None:
            _add_kinematics(r)  # D99: in mm
    elif d.statement == NO_CRACK and not seen_steel and not spall_only:
        r.measure_note = "Bank card found; there is no crack to measure."

    if spall or steel:  # D265: the viewer shows them also when no crack is left to trace
        r.photo = full
    if d.statement in (CRACK, UNSURE) and not edge_only:
        found = r.crack is not None and r.crack.found
        m = None if found else pixel_line(full, prob, d.mask, cut, readable)  # a tilted card spoils the mm, not the crack's place
        r.photo, r.pixel_crack = full, m
        traced = r.crack if found else m
        _keep_for_link(r, full, r.crack.main_path_px if found else (None if m is None else m.main_path_px), d.mask,
                       paths=None if traced is None else traced.branch_paths_px)
    if edge_only:
        line = EDGE_ONLY
    elif r.measured:
        c = r.crack
        line = (f"{d.reason} Confidence {d.confidence:.0%}. Widest {c.width_max_mm:.2f} ± "
                f"{c.width_uncertainty_mm:.2f} mm, length {c.length_main_mm:.0f} mm (bank card).")
    elif d.statement != NO_CRACK:
        line += " Width not measured: " + r.measure_note[0].lower() + r.measure_note[1:]
    elif spall_only:
        line = SPALL_ONLY
    r.reason = line
    if traced_line is not None and traced_line.any():
        red = np.asarray(Image.fromarray(traced_line.astype(np.uint8) * 255).resize((w, h), Image.NEAREST)) > 0
    else:
        red = _traced_mask(r.pixel_crack, w, h, d.mask) if d.statement in (CRACK, UNSURE) else d.mask
    r.overlay = _draw_card_and_widest(draw_overlay(work, red, r.statement, line), k, card,
                                      r.crack if r.measured else None, full)
    if d.statement in (CRACK, UNSURE):
        r.views = _views(work, prob, k, r.crack, r.measured)
        if r.kinematics is None:
            _add_kinematics(r)
    _add_anomaly(r, full, prob, d, card, spall)
    _steel_defects(r)
    return r


def _views(work, prob, k, crack, measured) -> dict:
    """The heatmaps and the enhanced view of photo 1 (D81); never stops an answer if one fails."""
    try:
        from app.views import make
        return make(work, prob, k, crack, measured)
    except Exception as e:  # noqa: BLE001  (a view is extra: the answer stands without it)
        print("views:", type(e).__name__, e, flush=True)
        return {}


@dataclass
class WallEntry:
    number: int
    statement: str
    thumb: bytes  # JPEG, long side WALL_THUMB
    large: bytes  # JPEG, long side WALL_LARGE, for the result's own page
    stats: dict  # MeasuredResult.to_dict()
    photo2: bytes | None = None  # JPEG of photo 2 (the whole element) with the crack in red (D62)
    photo2_clean: bytes | None = None  # photo 2 without marks: the expert's element label (D228); memory only
    views: dict = field(default_factory=dict)  # name -> JPEG: heatmaps and enhanced view of photo 1 (D81)
    parts_img: bytes | None = None  # JPEG of photo 2 with SAM 3.1's parts in colour (D74); in memory only
    zoom: bytes | None = None  # JPEG of photo 1, long side 2000, without marks, for the crack viewer (D83); memory only
    marks: dict | None = None  # the crack's points and widths for the viewer (crack_view.view_data), never exported


@dataclass
class Wall:
    """Shared results for the projector, in memory only; gone when the app stops (as the original). Nothing is
    written to disk (D204: the numbers once written for the 3D model are no longer written)."""
    size: int = WALL_SIZE
    _items: deque = field(default_factory=deque)
    _counts: Counter = field(default_factory=Counter)
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _next: int = 1

    def add(self, statement: str, image: Image.Image, stats: dict | None = None, views: dict | None = None,
            photo: Image.Image | None = None, marks: dict | None = None, replaces: int | None = None) -> int:
        """replaces: the number of an earlier reading of the same photo; it leaves the wall and its number is
        kept (D302: one photo, one case).
        Keeps a small JPEG for the wall, a larger one and the stats for the result's own page (added in the
        copy). Returns the result's number. The wall sorts by risk, so it shows the photo without the statement's
        band ("CRACK FOUND", D78); the sender's phone keeps it."""
        if image.info.get("photo_height"):
            image = image.crop((0, 0, image.width, image.info["photo_height"]))

        def jpeg(side: int) -> bytes:
            img = image.convert("RGB")
            img.thumbnail((side, side))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=85)
            return buf.getvalue()

        thumb, large = jpeg(WALL_THUMB), jpeg(WALL_LARGE)
        with self._lock:
            old = self._take(replaces)
            if old is not None:
                n = old.number
            else:
                n = self._next
                self._next += 1
            entry = WallEntry(n, statement, thumb, large, stats or {}, marks=marks)
            if photo is not None:  # the crack viewer's photo (D83), in memory only as the others
                from app.crack_view import photo_jpeg
                entry.zoom = photo_jpeg(photo)
            for name, v in (views or {}).items():  # in memory only, as the photo
                buf = io.BytesIO()
                im = v.convert("RGB")
                im.thumbnail((WALL_LARGE, WALL_LARGE))
                im.save(buf, "JPEG", quality=85)
                entry.views[name] = buf.getvalue()
            self._items.appendleft(entry)
            while len(self._items) > self.size:
                self._items.pop()
            self._counts[statement] += 1
        return n

    def _take(self, number: int | None) -> WallEntry | None:
        """Takes an entry off the wall (the lock held by the caller)."""
        e = next((e for e in self._items if e.number == number), None) if number is not None else None
        if e is not None:
            self._items.remove(e)
            self._counts[e.statement] -= 1
        return e

    def remove(self, number: int) -> bool:
        """An earlier reading leaves the wall when its sender stops sharing (D302)."""
        with self._lock:
            return self._take(number) is not None

    def items(self) -> list[tuple[str, bytes]]:
        """(statement, small JPEG), newest first: as the original."""
        with self._lock:
            return [(e.statement, e.thumb) for e in self._items]

    def entries(self) -> list[WallEntry]:
        with self._lock:
            return list(self._items)

    def set_photo2(self, number: int, image: Image.Image, attr: str = "photo2") -> bool:
        """Photo 2 with its crack in red (D62), or with SAM 3.1's parts (attr "parts_img", D74), for the gallery and
        the result page; in memory only, as photo 1."""
        img = image.convert("RGB")
        img.thumbnail((WALL_LARGE, WALL_LARGE))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
        with self._lock:
            for e in self._items:
                if e.number == number:
                    setattr(e, attr, buf.getvalue())
                    return True
        return False

    def set_marks(self, number: int, marks: dict | None) -> bool:
        """New crack-viewer data for a result still on the wall (after photo 2: angles, scale; D116, D117)."""
        with self._lock:
            for e in self._items:
                if e.number == number:
                    e.marks = marks
                    return True
        return False

    def update(self, number: int, stats: dict) -> bool:
        """New stats for a result still on the wall (after the element photo); False if it is gone."""
        with self._lock:
            for e in self._items:
                if e.number == number:
                    e.stats = stats
                    break
            else:
                return False
        return True

    def get(self, number: int) -> WallEntry | None:
        with self._lock:
            return next((e for e in self._items if e.number == number), None)

    def counts(self) -> dict[str, int]:
        with self._lock:
            return {s: self._counts[s] for s in STATEMENTS}


def analyse(data: bytes, consent: bool, share: bool, wall: Wall, model, device: str = "cpu",
            gpu: threading.Lock | None = None, scene_model=None, card_placed: bool = False,
            test: bool = False, previous: int | None = None, share_location: bool = False,
            replaces: int | None = None) -> MeasuredResult:
    """One upload, as the original: consent, size and format, then the pipeline. Only pixels are read.
    previous: the wall number of an earlier photo of the same crack, to compare with (D99).
    replaces: the wall number of an earlier reading of this same photo (an option changed): the new reading takes
    its place and number, or, not shared, takes it off the wall (D302)."""
    if not consent:
        raise ConsentMissing("Tick the consent box first.")
    photo = _open_photo(data)
    from app import place as place_mod
    meta = place_mod.read(data)  # the photo's own record: its time always, its place only when shared
    with gpu or threading.Lock():
        result = run_measured(photo, model, device, scene_model, card_placed)
    result.taken_at = meta["taken_at"]
    if share_location and place_mod.valid(meta["lat"], meta["lon"]):
        result.place = {"lat": meta["lat"], "lon": meta["lon"], "source": "photo", "accuracy_m": None}
    result.test = test
    result.previous = previous
    import time
    result.received_at = round(time.time(), 1)
    if previous is not None and result.statement in (CRACK, UNSURE):
        from measure.growth import compare
        before = wall.get(previous)
        result.growth = compare(None if before is None else before.stats, result.to_dict(), previous)
    if share:
        from app.crack_view import view_data
        # D253: the clean photo also when no crack was found, so a missed crack or spalling can be drawn on the wall
        clean = result.photo if result.photo is not None else ImageOps.exif_transpose(photo).convert("RGB")
        result.wall_number = wall.add(result.statement, result.overlay, result.to_dict(), result.views,
                                      clean, view_data(result), replaces=replaces)
    elif replaces is not None:
        wall.remove(replaces)
    steel_first(result, wall)  # D115: exposed steel is Category 3 at once, before photo 2
    return result


try:  # iPhone photos (HEIC/HEIF): read by pillow-heif when it is installed
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass


def _open_photo(data: bytes) -> Image.Image:
    """Size and format check; only the pixels are kept (rule 9)."""
    if len(data) > MAX_BYTES:
        raise PhotoRejected("The photo is larger than 10 MB.")
    try:
        with Image.open(io.BytesIO(data)) as img:
            if img.format not in ("JPEG", "PNG", "MPO", "HEIF", "HEIC"):
                raise PhotoRejected("Send a JPEG, PNG or HEIC/HEIF photo.")
            img.load()
            return img.copy()
    except (OSError, Image.DecompressionBombError) as e:
        raise PhotoRejected("This file could not be read as a photo.") from e


def _suggestion_dict(s: PatternSuggestion | None) -> dict | None:
    return None if s is None else s.to_dict()


def element_dict(a: ElementAnswer) -> dict:
    from element.predict import matrix_element
    key = matrix_element(a)
    return {"answer": a.element, "matrix_element": key, "name": ELEMENTS.get(key) if key else None,
            "could_be_column": a.could_be_column, "probability": round(a.probability, 3), "reason": a.reason,
            "source": "told by the team" if a.said else "element model, a suggestion", "said": a.said}


def say_element(result: MeasuredResult, said: dict, wall: Wall | None = None) -> bool:
    """D280: a test case without a photo of the whole element: the team says which element it is, and whether it runs up
    or across in the close-up, so the crack's direction is read against it. Only for TEST cases; then the written rules
    as always, with the position not known. False when nothing usable was said."""
    element, runs = said.get("element"), said.get("runs")
    if not result.test or result.element is not None or element not in ("column", "beam", "wall"):
        return False
    result.element = ElementAnswer(element, False, 1.0, "Told by the team: there is no photo of the whole element.", said=True)
    shape = ((result.crack.to_dict().get("shape") if result.measured else None) or result.pixel_shape or {})
    a = shape.get("angle_to_vertical_deg")
    result.location = {"linked": False, "position": "unknown", "reason": "No photo of the whole element: position not known."}
    if a is not None and runs in ("up", "across"):
        result.location["crack_to_axis_deg"] = float(a) if runs == "up" else 90.0 - float(a)
    auto_triage(result, wall)
    return True


def analyse_element(data: bytes, result: MeasuredResult, wall: Wall, model, device: str = "cpu",
                    gpu: threading.Lock | None = None, scene_model=None, crack_model=None,
                    spalling_model=None, parts_model=None) -> ElementAnswer:
    """The second photo, of the whole element: same checks as the crack photo, only pixels read, never saved (rule 9).
    A close-up cannot show the element: with a scene model it is refused with a hint (D54). The answer is stored on
    the result and, when shared, on its wall entry."""
    from element.predict import read_element
    photo = _open_photo(data)
    with gpu or threading.Lock():
        if scene_model is not None:
            s = scene_mod.check(scene_model, photo, device, "element")
            if not s.ok:
                raise PhotoRejected(s.reason)
        result.element = read_element(model, photo, device)
        if crack_model is not None:  # where the crack is on the element and how large next to it (D61)
            from element.photo2 import read as read_on_element
            result.on_element = read_on_element(crack_model, photo, device)
        if spalling_model is not None:
            from element.spalling import seen
            result.spalling, result.spalling_p = seen(spalling_model, photo, device)
    locate_crack(result, photo)
    crack_from_link(result, photo)
    if parts_model is not None:
        find_parts_for(result, photo, parts_model, gpu)
        from triage.element_rule import with_parts
        result.element = with_parts(result.element, result.parts)  # D226: SAM settles an unsure element
        frame_from_parts(result)
        estimate_scale(result, ImageOps.exif_transpose(photo).size)  # D116: a door, when there is no card
    # D62 for drawn test photos only; D113: never for real photos, where the damage on photo 2 is not the crack's width
    result.estimate = estimate_from_photo2(result) if result.test and not result.real_photos else None
    if result.wall_number is not None and result.on_element is not None and result.on_element.overlay is not None:
        wall.set_photo2(result.wall_number, photo2_picture(result))
    if result.wall_number is not None and result.parts_preview is not None:
        wall.set_photo2(result.wall_number, result.parts_preview, "parts_img")
    if result.wall_number is not None:  # D228: the clean photo 2, for the expert's element label
        wall.set_photo2(result.wall_number, ImageOps.exif_transpose(photo), "photo2_clean")
    auto_triage(result, wall)
    if result.wall_number is not None:  # the wall's viewer reads the angles and the scale from photo 2 too
        from app.crack_view import view_data
        wall.set_marks(result.wall_number, view_data(result))
    return result.element


LINKED = "photo 1's crack carried into photo 2 through the {via} (the same crack)"
NOT_LINKED = ("Photo 2 could not be linked to photo 1, and from far away the crack model can mark something else: "
              "the crack's place on the element is not known.")


def crack_from_link(result: MeasuredResult, photo: Image.Image) -> None:
    """The crack in photo 2 (D75). Linked (bank card or key points): photo 1's crack, every branch, carried across by
    the link: the same crack by construction, even where it is too thin to see from far. Not linked: photo 2's own
    reading only for a TEST case without a card (a crop of photo 2, D63); otherwise the place is not known, since the
    crack model on a far photo can mark a plant or a frame (Luis's field test, 11 Nov)."""
    from element import photo2
    on, loc = result.on_element, result.location or {}
    if on is None or not on.size_px:
        return
    linked = loc.get("linked") and result.link_crack_element is not None
    if not linked:
        if not (result.test and result.card is None) and on.found:
            plain = ImageOps.exif_transpose(photo).convert("RGB").resize(on.size_px)
            result.on_element = photo2.CrackOnElement(False, reason=NOT_LINKED, size_px=on.size_px)
            result.on_element.overlay = plain
        return
    from element.locate import Location
    lm = Location(True, "unknown", "")
    lm.link_map = result.link_map
    full_w = ImageOps.exif_transpose(photo).width
    s = on.size_px[0] / full_w  # element photo's own pixels -> photo 2 as analysed
    main = result.link_crack_element * s
    branches = [c * s for c in (lm.carry(b) for b in (result.link_network_px or [])) if c is not None and len(c) >= 2]
    # D95: the carried crack seeds the tracing of photo 2 itself, so the crack is followed across the whole element
    grown = photo2.grow_from_seed(photo, on.size_px, branches or [main], getattr(on, "mask", None))
    if grown:
        branches = grown
        main = max(grown, key=lambda b: float(np.linalg.norm(np.diff(b, axis=0), axis=1).sum()))
    new = photo2.place(main, on.size_px, None, branches or None)
    via = loc.get("via") or "link"
    new.frame_source, new.source = photo2.WHOLE_PHOTO, LINKED.format(via=via) + (
        ", then traced on this photo from there" if grown else "")
    new.reason = f"{new.reason[:-1]}, {new.source}."
    if result.link_width_px is not None and len(main) >= 2:  # photo 1's width, carried at the link's local scale
        c = np.asarray(result.link_line_px, float)
        a = lm.carry(c[[0, -1]])
        k = float(np.linalg.norm(a[1] - a[0]) * s / max(np.linalg.norm(c[-1] - c[0]), 1e-6))
        new.width_px_max, new.width_px_median = result.link_width_px[0] * k, result.link_width_px[1] * k
        new.length_px = float(np.linalg.norm(np.diff(main, axis=0), axis=1).sum())
    img = ImageOps.exif_transpose(photo).convert("RGB").resize(on.size_px)
    d = ImageDraw.Draw(img)
    lw = max(3, img.width // 160)
    for b in (branches or [main]):
        d.line([tuple(p) for p in b], fill=(255, 45, 149), width=lw)
    new.overlay = img
    result.on_element = new


FRAME_PARTS = ("column", "beam", "wall")  # SAM parts that can be the element holding the crack (D74)
FRAME_MIN_SHARE = 0.25  # the outline must hold at least this share of the crack's points (illustrative)


def frame_from_parts(result: MeasuredResult) -> None:
    """The element's outline in photo 2 from SAM 3.1 (D74): the column, beam or wall mask holding most of photo 2's
    crack, the model's element first when it holds enough. The crack is then read relative to that outline, not to
    the whole photo. Without SAM, or no outline holding the crack, the whole photo stays the frame (said so)."""
    on, parts = result.on_element, result.parts
    things = getattr(result, "parts_things", None)
    if on is None or not on.found or not things or not on.network_px or not on.size_px:
        return
    w, h = on.size_px
    pts = np.vstack(on.network_px)
    want = (result.element.element if result.element is not None else None)
    best = None
    for part, mask, score in things:
        if part not in FRAME_PARTS:
            continue
        mh, mw = mask.shape
        xs = np.clip((pts[:, 0] / max(w - 1, 1) * (mw - 1)).round().astype(int), 0, mw - 1)
        ys = np.clip((pts[:, 1] / max(h - 1, 1) * (mh - 1)).round().astype(int), 0, mh - 1)
        share = float(mask[ys, xs].mean())
        key = (share >= FRAME_MIN_SHARE and part == want, share)
        if share >= FRAME_MIN_SHARE and (best is None or key > best[0]):
            best = (key, part, mask, score, share)
    if best is None:
        return
    _, part, mask, score, share = best
    yy, xx = np.nonzero(mask)
    mh, mw = mask.shape
    frame = (xx.min() / mw, yy.min() / mh, (xx.max() + 1) / mw, (yy.max() + 1) / mh)
    on.reframe(frame, f"SAM 3.1's outline of the {part} ({share:.0%} of the crack on it, score {score:.2f})")


def photo2_picture(result: MeasuredResult) -> Image.Image:
    """Photo 2 with the crack in red and, when SAM gave it, the element's outline box in white (D74)."""
    on = result.on_element
    img = on.overlay.convert("RGB").copy()
    if on.frame is not None and tuple(on.frame) != (0.0, 0.0, 1.0, 1.0):
        x0, y0, x1, y1 = on.frame
        d = ImageDraw.Draw(img)
        d.rectangle([x0 * img.width, y0 * img.height, x1 * img.width - 1, y1 * img.height - 1],
                    outline=(255, 255, 255), width=max(2, img.width // 200))
    return img


def estimate_scale(result: MeasuredResult, photo2_size: tuple[int, int]) -> None:
    """D116: without a bank card, a door seen whole in photo 2 gives an estimated scale, carried to photo 1 through the
    link of the two photos. Needs SAM 3.1's masks of photo 2 and the link; else nothing (the width stays unknown)."""
    from element.locate import Location
    from measure import photo2_scale as ps
    result.scale_estimate = None
    if result.card is not None or result.measured or result.link_map is None or not result.parts_things:
        return
    door = ps.door_in(result.parts_things, photo2_size)
    lm = Location(True, "unknown", "")
    lm.link_map = result.link_map
    scale = ps.scale_from_door(door, ps.local_scale(lm.carry, result.link_line_px, result.link_k))
    m = result.pixel_crack
    if scale is None or m is None or not m.found:
        return
    scale["crack"] = ps.widths(scale, m.width_max_mm, m.width_median_mm, m.length_main_mm)  # pixels: no card
    if scale["crack"] is None:  # D126: the photo is too far for a width (over 1/3 mm per pixel)
        scale["note"] = (f"The photo is too far for a width ({scale['mm_per_px']:.1f} mm per pixel, at most "
                         f"{ps.MAX_MM_PER_PX:.2f} needed): take it again closer, with a bank card.")
    result.scale_estimate = scale


def estimate_from_photo2(result: MeasuredResult) -> dict | None:
    """TEST cases only (D62): the crack's width and length estimated from photo 2, assuming the element fills the photo
    and has its typical size. Coarse (one pixel of uncertainty). None without a crack measured on photo 2, or when the
    crack was measured with a bank card (then the measurement is used)."""
    from element.predict import matrix_element
    from element.sizes import MATRIX_TO_SHAPE, SIZES
    on = result.on_element
    if result.measured or result.card is not None or on is None or not on.found or on.width_px_max is None \
            or not on.size_px:  # never with a card in photo 1: a tilted card asks for a retake, not a guess (D75)
        return None
    shape = MATRIX_TO_SHAPE.get(matrix_element(result.element) or "", "wall")
    if shape == "slab":
        return None
    (dx, _, dz), _ = SIZES[shape]
    x0, y0, x1, y1 = on.frame or (0.0, 0.0, 1.0, 1.0)
    w, h = on.size_px[0] * (x1 - x0), on.size_px[1] * (y1 - y0)  # the element's size in photo 2's pixels
    mm_per_px = dx / w if shape == "beam" else dz / h  # a beam spans its outline's width, a column or wall its height
    return {"width_max_mm": round(on.width_px_max * mm_per_px, 1),
            "width_median_mm": round((on.width_px_median or on.width_px_max) * mm_per_px, 1),
            "uncertainty_mm": round(mm_per_px, 1), "length_mm": round((on.length_px or 0) * mm_per_px),
            "mm_per_px": round(mm_per_px, 2),
            "basis": f"the width of the damage marked on photo 2 (often a spalled strip, not the crack's opening), "
                     f"estimated with the {shape} assumed to fill {on.frame_source} and to be "
                     f"{dx if shape == 'beam' else dz} mm {'long' if shape == 'beam' else 'high'}; not measured (TEST only)"}


def locate_crack(result: MeasuredResult, photo: Image.Image) -> None:
    """Where on the element the crack is, from the two photos linked (D66). No crack photo kept: nothing is read."""
    from element.locate import locate
    from element.predict import matrix_element
    if result.link_grey is None:
        return
    loc = locate(result.link_grey, result.link_line_px, np.asarray(ImageOps.exif_transpose(photo).convert("RGB")),
                 matrix_element(result.element), result.link_card, result.link_card_size)
    result.location, result.location_preview = loc.to_dict(), loc.preview
    result.link_crack_element = loc.crack_px
    result.link_map = loc.link_map
    result.link_down = loc.down


PARTS_SIDE = 1600  # the element photo's long side for SAM 3.1 (it reads 644 px anyway)


def find_parts_for(result: MeasuredResult, photo: Image.Image, segment, gpu: threading.Lock | None = None) -> None:
    """Which part the crack lies on, from SAM 3.1's masks (D70). Since D226 it can settle an element the element
    model is unsure of (`element_rule.with_parts`); the position and the angle stay as they are (rule 5). If SAM fails (memory), the app goes on without it."""
    from element.parts import find_parts
    rgb = np.asarray(ImageOps.exif_transpose(photo).convert("RGB"))
    k = min(1.0, PARTS_SIDE / max(rgb.shape[:2]))
    if k < 1.0:
        rgb = np.asarray(Image.fromarray(rgb).resize((round(rgb.shape[1] * k), round(rgb.shape[0] * k))))
    crack = None if result.link_crack_element is None else result.link_crack_element * k
    on = result.on_element
    network = None
    if on is not None and on.found and on.path_px is not None and on.size_px:
        # the crack exactly as the element photo shows it (D95): its line and every branch, the same crack in both
        s = rgb.shape[1] / on.size_px[0]
        crack = on.path_px * s
        network = [b * s for b in (on.network_px or []) if len(b) >= 2] or None
    try:
        with gpu or threading.Lock():
            p = find_parts(rgb, crack, segment, network)
    except Exception as e:  # noqa: BLE001  any failure of the optional model must not stop the triage
        result.parts = {"on": None, "name": None, "reason": f"SAM 3.1 could not run on this photo ({type(e).__name__}).",
                        "source": "SAM 3.1 (D70)"}
        result.parts_preview = None
        return
    result.parts, result.parts_preview = p.to_dict(), p.preview
    result.parts_things = [(part, m, s) for part, m, s in (p.things or [])]  # in memory only, for the frame (D74)
    try:
        whole_element(result, photo, rgb, p)
    except Exception as e:  # noqa: BLE001  the whole-element tracing is shown only; it never stops the triage
        result.warnings.append(f"Whole-element tracing not run ({type(e).__name__}).")


def _photo1_inside_close_up(result: MeasuredResult, photo: Image.Image, nets: list, w: int, h: int) -> list:
    """D114: where photo 1 was taken, photo 2 shows photo 1's own cracks (traced close, cut out of spalls), carried by
    the link; photo 2's own tracing only outside that area. Unchanged when the photos are not linked."""
    if result.link_map is None or result.link_grey is None or not result.link_network_px:
        return nets
    from element.locate import Location
    lm = Location(True, "unknown", "")
    lm.link_map = result.link_map
    s = w / ImageOps.exif_transpose(photo).width  # element photo's own pixels -> photo 2 as analysed
    gh, gw = result.link_grey.shape[:2]
    box = lm.carry(np.array([[0, 0], [gw - 1, 0], [gw - 1, gh - 1], [0, gh - 1]], float))
    if box is None:
        return nets
    inside = _poly_mask(box * s, w, h)
    if not inside.any() or inside.mean() > 0.9:
        return nets
    carried = [c * s for c in (lm.carry(b) for b in result.link_network_px) if c is not None and len(c) >= 2]
    return _cut_lines(nets, inside) + carried


def _poly_mask(poly, w: int, h: int) -> np.ndarray:
    import cv2
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(poly, float)).astype(np.int32)], 1)
    return m > 0


def _lines_mask(nets: list, w: int, h: int) -> np.ndarray:
    m = np.zeros((h, w), bool)
    for b in nets:
        for q in np.asarray(b, float).astype(int):
            m[min(h - 1, max(0, q[1])), min(w - 1, max(0, q[0]))] = True
    return m


ELEMENT_TINT = (34, 211, 238)  # the app's light blue: the element the crack lies on, on photo 2


def tint_element(img: Image.Image, mask: np.ndarray, alpha: float = 0.32) -> Image.Image:
    """Photo 2 with the element the crack lies on coloured and outlined (review 26 Nov 2026). mask: the image's size."""
    a = np.asarray(img.convert("RGB")).astype(float)
    m = np.asarray(mask, bool)
    if m.shape != a.shape[:2] or not m.any():
        return img.convert("RGB").copy()
    a[m] = (1 - alpha) * a[m] + alpha * np.array(ELEMENT_TINT, float)
    edge = m & ~ndimage.binary_erosion(m, iterations=max(2, img.width // 300))
    a[edge] = ELEMENT_TINT
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def whole_element(result: MeasuredResult, photo: Image.Image, rgb: np.ndarray, p) -> None:
    """Every crack and spalled area on the whole element (D96), inside the outline of the part the crack lies on;
    the element photo and the parts view are both drawn from it, so they always show the same crack."""
    from element import photo2
    from element.parts import preview
    on = result.on_element
    if on is None or not on.found or not on.size_px or not p.on or not p.things:
        return
    w, h = on.size_px
    region = np.zeros((rgb.shape[0], rgb.shape[1]), bool)
    s0 = rgb.shape[1] / w
    pts = np.vstack([np.asarray(b, float) for b in (on.network_px or [on.path_px]) if b is not None and len(b)]) * s0
    pts = np.clip(np.round(pts).astype(int), 0, [rgb.shape[1] - 1, rgb.shape[0] - 1])
    best = 0
    for part, m, _ in p.things:  # D97: the one outline holding the crack, not every wall SAM found
        if part == p.on and m.shape == region.shape:
            hit = int(m[pts[:, 1], pts[:, 0]].sum())
            if hit > best:
                best, region = hit, m.copy()
    if not region.any():
        for part, m, _ in p.things:
            if part == p.on:
                region |= m
    if not region.any():
        return
    small = np.asarray(Image.fromarray(region.astype(np.uint8) * 255).resize((w, h))) > 0
    lab, n = ndimage.label(small)  # D97: the piece of the outline holding the crack (SAM gives all walls as one)
    if n > 1:
        q = np.clip(np.round(pts / s0).astype(int), 0, [w - 1, h - 1])
        hits = np.bincount(lab[q[:, 1], q[:, 0]], minlength=n + 1)
        hits[0] = 0
        if hits.max() > 0:
            small = lab == hits.argmax()
    sam = getattr(photo2.grow_from_seed, "last_sam", None)
    nets = photo2.trace_whole_element(photo, (w, h), small, on.network_px or [on.path_px], getattr(on, "mask", None),
                                      sam if sam is not None and sam.shape == (h, w) else None)
    main = max(nets, key=lambda b: float(np.linalg.norm(np.diff(b, axis=0), axis=1).sum()))
    new = photo2.place(main, (w, h), on.frame if on.frame is not None else None, nets)
    for k in ("path_uv", "extent", "centre_uv", "reason", "network_uv", "path_px", "network_px"):
        setattr(on, k, getattr(new, k))
    on.source = f"{on.source}; every crack inside the {p.on}'s outline traced on this photo (D96)"
    work = ImageOps.exif_transpose(photo).convert("RGB").resize((w, h))
    spall = []
    try:  # spalled areas on the element, the same rules as on the close-up (D93), inside the outline
        from anomaly import spalling_sam
        lines = np.zeros((h, w), bool)
        for b in nets:
            for q in b.astype(int):
                lines[min(h - 1, max(0, q[1])), min(w - 1, max(0, q[0]))] = True
        spall = [f for f in (spalling_sam.find(work, lines, ~small) or []) if f["share"] > 0]
    except Exception:
        spall = []
    on.spalling_px = [np.asarray(f["outline"], float) * (w, h) for f in spall]
    steel_px = []
    try:  # D112: exposed steel inside the element's outline (a window grille or railing outside it does not count)
        import cv2
        from element.steel import MIN_SHARE, find
        st = find(work, keep_mask=True)
        if st is not None:
            m = st.get("mask")
            m = (np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((w, h))) > 0) if m is not None else None
            inside = m & small if m is not None else None
            seen = bool(inside is not None and inside.mean() >= MIN_SHARE and inside.sum() >= 0.5 * m.sum())
            result.steel_element = {"seen": seen, "score": st.get("score") if seen else None,
                                    "prompt": st.get("prompt") if seen else None}
            if seen:
                cs, _ = cv2.findContours(inside.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                steel_px = [c.reshape(-1, 2).astype(float) for c in cs if cv2.contourArea(c) >= 20]
    except Exception:  # noqa: BLE001  never stops the triage
        pass
    cut = np.zeros((h, w), bool)
    for poly in list(on.spalling_px) + steel_px:  # D111: no crack line drawn inside a spall or on the steel
        cut |= _poly_mask(poly, w, h)
    if cut.any():  # D114: nor along its rim
        cut = ndimage.binary_dilation(cut, iterations=max(1, round(SPALL_CUT_SHARE * max(w, h))))
    nets = _photo1_inside_close_up(result, photo, nets, w, h)  # D114: the two photos show the same cracks
    near = ndimage.binary_dilation(_lines_mask(nets, w, h), iterations=max(2, round(0.02 * max(w, h))))
    result.spalling_element = bool(any((_poly_mask(poly, w, h) & near).any() for poly in on.spalling_px))
    if cut.any():
        nets = _cut_lines(nets, cut)
    on.element_mask = small  # the element the crack lies on, photo 2's size
    img = tint_element(work, small)  # coloured in the app's light blue, the cracks drawn over it
    d = ImageDraw.Draw(img)
    lw = max(3, img.width // 160)
    for poly in on.spalling_px:
        d.polygon([tuple(q) for q in poly], outline=(255, 92, 122), width=lw)
    for poly in steel_px:
        d.polygon([tuple(q) for q in poly], outline=(239, 68, 68), width=lw)
    for b in nets:
        d.line([tuple(q) for q in b], fill=(255, 45, 149), width=lw)
    on.overlay = img
    s = rgb.shape[1] / w  # the parts view: the same cracks and spalled areas
    pv = preview(rgb, p.things, [b * s for b in nets], p.on)
    if on.spalling_px:
        k = pv.width / rgb.shape[1]
        dd = ImageDraw.Draw(pv)
        for poly in on.spalling_px:
            dd.polygon([tuple(q) for q in poly * s * k], outline=(255, 92, 122), width=max(2, pv.width // 250))
    result.parts_preview = pv


def steel_seen(result: MeasuredResult) -> bool:
    """Exposed steel on the close-up or inside the element's outline on photo 2 (D107, D112)."""
    return bool((result.exposed_steel or {}).get("seen")) or bool((result.steel_element or {}).get("seen"))


def _cut_lines(nets: list, cut: np.ndarray) -> list:
    """The crack lines without their points inside a spalled area or on exposed steel (D111): split into the pieces
    outside it; a piece of one point is dropped."""
    h, w = cut.shape
    out = []
    for b in nets:
        b = np.asarray(b, float)
        q = np.clip(np.round(b).astype(int), 0, [w - 1, h - 1])
        inside = cut[q[:, 1], q[:, 0]]
        run = []
        for pt, i in zip(b, inside):
            if i:
                if len(run) >= 2:
                    out.append(np.asarray(run))
                run = []
            else:
                run.append(pt)
        if len(run) >= 2:
            out.append(np.asarray(run))
    return out


def on_balcony(result) -> bool:
    """D284 (Enrique, case C16): SAM 3.1 finds the crack on a balcony, or along its border, on photo 2 (D70)."""
    p = getattr(result, "parts", None) or {}
    return "balcony" in (p.get("on"), p.get("border_with"))


def rust_seen(result) -> bool:
    """D284: a rust stain among the other defects on the close photo (D89): corrosion, read by rule 4 of the matrix."""
    an = getattr(result, "anomaly", None) or {}
    return any(isinstance(d, dict) and d.get("kind") == "rust" for d in (an.get("defects") or []))


def level_for(result: MeasuredResult, element: str | None, position: str, pattern: str | None,
              rust_stain: bool = False, confidence: float | None = None,
              wall_angle_deg: float | None = None) -> LevelResult:
    """The level for these inputs from the written score of the matrix v1.1 (rule 5, D219, src/triage/score.py). No
    width (no bank card, or too few pixels) gives Not sure yet; never a "safe" answer. confidence: the crack model's
    when not given. position and wall_angle_deg are kept for the expert's page; the score does not read them."""
    c = result.crack.matrix_input() if result.measured else None
    estimated = False
    if c is None and result.test and result.estimate:  # D62: test cases only, labelled as an estimate
        c = {"width_mm": result.estimate["width_max_mm"], "width_uncertainty_mm": result.estimate["uncertainty_mm"]}
    est = (result.scale_estimate or {}).get("crack") if c is None else None
    if est:  # D116: mm from a door in photo 2, an estimate with its error
        c, estimated = {"width_mm": est["width_max_mm"], "width_uncertainty_mm": est["uncertainty_mm"]}, True
    conf = confidence if confidence is not None else result.confidence
    conf = conf if conf is not None else float("nan")
    # D219: the category is the score of the matrix v1.1, E + M + S + C (src/triage/score.py); the gates stay first
    from triage import score
    a = result.answers or {}
    flags = flags_of(a) + (("collapse",) if a.get("sagging") == "yes" and "collapse" not in flags_of(a) else ())
    model_wall = getattr(getattr(result, "element", None), "element", None) == "wall"  # infill or not: unknown
    return score.assess(pattern, element, c["width_mm"] if c else None, conf, result.statement != "Retake",
                        width_uncertainty_mm=c["width_uncertainty_mm"] if c else 0.0, width_estimated=estimated,
                        exposed_steel=steel_seen(result),  # D112: steel on either photo is Category 3
                        spalling=any(getattr(result, k, None) for k in ("spalling", "spalling_close", "spalling_element")),
                        rust_stain=rust_stain or rust_seen(result),  # D284: the rust the autoencoder finds (D89)
                        growing=(result.growth or {}).get("grown") is True,  # D103: grown beyond the error
                        red_flags=flags,  # D216; a sagging beam or ceiling after the photo is D2
                        answers=a, seismic=seismic_of(result) if hasattr(result, "place") else None,
                        wall_from_model=model_wall,
                        finish_loss_only=bool(getattr(result, "finish_loss_only", False)),  # D235
                        small_loss=bool(getattr(result, "small_loss", False)  # D277; not when photo 2 shows more
                                        and not getattr(result, "spalling_element", None)),
                        balcony=on_balcony(result))  # D284 (Enrique): a balcony carries only itself


def answer_signs(answers: dict | None) -> tuple[str, ...]:
    from app.questions import signs
    return signs(answers or {})


def where_on_element(result: MeasuredResult, element: str | None) -> tuple[str, str | None]:
    """The crack's position on the element and why. First the two photos linked (D66, D67): the strict reading, which
    alone can say "middle" for a real upload. Else the crack found on photo 2 itself (D62): an end zone counts, but
    "middle" only for TEST cases, since it assumes the element fills the photo; a real upload then stays unknown
    (counted as an end zone, never lower; rule 2)."""
    loc = result.location or {}
    if loc.get("position", "unknown") != "unknown":
        return loc["position"], loc.get("reason")
    on = result.on_element
    if on is not None and getattr(on, "found", False):
        p = on.position("beam" if element == "beam" else element)
        # Luis, 15 Dec 2026: the crack found on photo 2 is enough; "middle" needs the element's own outline in it
        # (SAM 3.1, frame_from_parts), not the whole photo taken for the element (else it stays counted as an end)
        from element import photo2
        outlined = getattr(on, "frame_source", photo2.WHOLE_PHOTO) != photo2.WHOLE_PHOTO
        if p == "end_zone" or (p == "middle" and (result.test or outlined)):
            return p, "read from the crack on the photo of the whole element" + (" (TEST case)" if p == "middle" and not outlined else "")
    return "unknown", loc.get("reason")


def auto_triage(result: MeasuredResult, wall: Wall | None = None) -> LevelResult | None:
    """The level, given by itself once the element photo is in (D55): the model's element, the written rules' type
    and the written risk matrix. Any doubt gives Not sure yet, never a category: an element the model is unsure of,
    a type the rules call unclear, no width. The position comes from the two photos when they can be linked
    (D66); otherwise it is unknown and counts as an end zone (never lower).
    Stored on the result and on its wall entry; None before the element photo."""
    from element.predict import matrix_element
    if result.element is None or result.statement not in ("Crack found", "Not sure yet"):
        return None
    element = matrix_element(result.element)
    s = result.suggested_pattern()
    pattern = s.pattern if s is not None and s.pattern and s.clear else None
    conf = min(result.confidence if result.confidence is not None else 0.0, result.element.probability)
    position, position_reason = where_on_element(result, element)
    spalled = bool(result.spalling or result.spalling_close or result.spalling_element)
    level = level_for(result, element, position, pattern, confidence=conf,
                      wall_angle_deg=s.wall_angle_deg if s is not None and not spalled else None)
    why = [result.element.reason] if element is None else []
    on = result.on_element
    if on is not None and on.found:  # what photo 2 added (D61)
        why.append(f"From the photo of the element: the crack spans about {on.extent:.0%} of it, "
                   f"{POSITION_NAMES[position]}.")
    if (result.exposed_steel or {}).get("seen"):
        why.insert(0, "Exposed steel on the close-up (SAM 3.1): Category 3 straight away, the crack is not needed.")
    elif (result.steel_element or {}).get("seen"):
        why.insert(0, "Exposed steel on the element photo (SAM 3.1): Category 3 straight away, the crack is not needed.")
    if result.spalling_element:
        why.append("Spalling at the crack on the element photo: the crack is not drawn inside it.")
    if result.spalling_close:
        why.append("Spalling on the close-up: the crack is measured only outside it.")
    if result.spalling:
        why.append(f"Spalling or exposed bars seen on the photo of the element ({result.spalling_p:.0%}).")
    if (result.growth or {}).get("grown") is True:
        why.append(result.growth["reason"])
    est = (result.scale_estimate or {}).get("crack")
    if steel_seen(result):
        why.insert(0, "SAM 3.1 sees possible exposed steel on the close-up.")
    if not result.measured and est:
        why.append(f"Width ≈ {est['width_max_mm']:.2f} ± {est['uncertainty_mm']:.2f} mm, estimated from "
                   f"{result.scale_estimate['name']} ({result.scale_estimate['basis']}).")
    elif not result.measured and (result.scale_estimate or {}).get("note"):  # D126: too far for a width
        why.append(result.scale_estimate["note"])
    elif not result.measured and result.test and result.estimate:
        why.append(f"Width {result.estimate['width_max_mm']:g} ± {result.estimate['uncertainty_mm']:g} mm "
                   f"{result.estimate['basis']}.")
    elif not result.measured:
        why.append("The width needs a bank card next to the crack." if s is not None and s.pattern else
                   "The width needs a bank card next to the crack, and the crack type is not clear from the photo.")
    elif pattern is None:
        why.append("The crack type is not clear from the photo.")
    result.triage = {"source": AUTO_SOURCE, "element": element,
                     "element_name": ELEMENTS.get(element) if element else None,
                     "element_probability": round(result.element.probability, 3), "position": position,
                     "position_name": POSITION_NAMES[position],
                     "position_reason": position_reason, "pattern": pattern,
                     "pattern_name": PATTERN_NAMES.get(pattern) if pattern else None,
                     "pattern_suggested": s.pattern if s is not None else None,
                     "confidence": round(conf, 3), "level": level.level, "reason": level.reason,
                     "why": " ".join(w for w in why if w), "engineer_review": level.engineer_review,
                     "next_step": level.next_step,
                     "role": ROLE.get(element) if element else None,  # D164: main or secondary
                     "role_name": ROLE_NAMES.get(element) if element else None,
                     "mode": MODES.get(pattern) if pattern else None,  # D167
                     "score": level.score,  # D219: E, M, S, C, best and worst
                     "estimated": getattr(level, "estimated", False),  # D220: the width, so S, is estimated
                     "raised_by": list(getattr(level, "raised_by", []) or []),  # D231: what raised C, for the matrix
                     "risks": level.risks()}  # D219: risk now without the hazard, the next earthquake the full score
    if wall is not None and result.wall_number is not None:
        wall.update(result.wall_number, result.to_dict())
    return level


def wall_key_ok(given: str | None, key: str | None) -> bool:
    return bool(given) and bool(key) and hmac.compare_digest(given, key)


def make_qr(url: str, path=None) -> Image.Image:
    img = qrcode.make(url, box_size=12, border=2).get_image().convert("RGB")
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
    return img


TUNNEL_URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def tunnel_url(line: str) -> str | None:
    """The quick tunnel prints its random https link once in its log; find it."""
    m = TUNNEL_URL.search(line)
    return m.group(0) if m else None
