"""D216: Enrique Corres Sojo's red flags (D1 to D8), asked as one question with pictures before the photo. Any one the
resident taps is Category 3 at once, whatever the photo shows, with "leave" in its one-sentence reason: a written rule
(rule 5), confirmed by an engineer (rule 4). Not tapping any says nothing: it never lowers a level.
Spec: spec/features/red_flags.md."""

from __future__ import annotations

# key -> (Enrique's code, words, what to do now); the order is his
FLAGS = {
    "lean": ("D1", "the building or a storey leans", "leave the building"),
    "collapse": ("D2", "part has collapsed or a floor or ceiling sags", "leave the building"),
    "bars": ("D3", "bars are bent or the concrete core is crushed in a column or wall", "leave the building"),
    "xcol": ("D4", "a column has an X or diagonal crack and pieces fall off", "leave the building"),
    "stairs": ("D5", "the stairs have come away from the floor or wall", "leave the building, not by these stairs"),
    "ground": ("D6", "the ground cracks, the slope moves or the building sinks", "leave the building"),
    "loose": ("D7", "a parapet, chimney, gable or facade panel is loose",
              "keep everyone away from below and around it: that area is red"),
    "danger": ("D8", "there is a gas smell, exposed live wires or flooding",
               "leave, do not switch anything on or off, and call the emergency number and the gas or power company"),
    # the resident sees at most six pictures, so two pictures stand for two red flags each; the rule is the same (any one
    # is Category 3) and the reason names both, as the resident saw one or the other
    "sinks": ("D1/D6", "the building or a storey leans, or the ground cracks, slides or sinks", "leave the building"),
    "falls": ("D2/D5", "part has collapsed, a floor or ceiling sags, or the stairs have come away",
              "leave the building, not by damaged stairs"),
}


def flags_of(answers: dict | None) -> tuple[str, ...]:
    """The red flags in the resident's answers, in Enrique's order; unknown keys are dropped."""
    said = (answers or {}).get("red_flags")
    return tuple(k for k in FLAGS if isinstance(said, (list, tuple)) and k in said)


def reason(flags: tuple[str, ...]) -> str:
    """One sentence: what was seen and what to do now (rule: every output carries a one-sentence reason)."""
    seen = [FLAGS[k] for k in flags if k in FLAGS]
    if not seen:
        raise ValueError("no red flag")
    what = "; ".join(f"{w} ({code})" for code, w, _ in seen)
    dos = list(dict.fromkeys(d for _, _, d in seen))
    if any(d.startswith("leave") for d in dos):  # leaving covers keeping away; the most specific "leave" first
        dos = sorted((d for d in dos if d.startswith("leave")), key=len, reverse=True)[:1]
    return f"Red flag: {what}; {' and '.join(dos)} until an engineer has seen it (D216)."
