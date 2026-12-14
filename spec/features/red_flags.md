# Feature: red flags, short columns and earlier damage (D216)

Status: specified and coded on 8 Dec 2026. Enrique's parts A and D (call of 30 Nov 2026).

## Red flags (`src/triage/red_flags.py`)
One question in the drawing, first in the Building chapter: "Do you see any of these? Tap all", a picture per answer (`ALARMS` in `builder_art.js`):

| Key | Code | Picture |
|---|---|---|
| lean | D1 | The building or one floor leans |
| collapse | D2 | Part fell down, or a floor or ceiling sags |
| bars | D3 | A post or wall: bent bars, or crushed concrete |
| xcol | D4 | A post with an X crack, pieces falling off |
| stairs | D5 | The stairs came away from the floor or wall |
| ground | D6 | Cracks in the ground, the slope moves, it sinks |
| loose | D7 | Loose parapet, chimney, gable or wall panel |
| danger | D8 | Gas smell, live wires, or flooding |

- Any one tapped: **Category 3** at once (`assess(..., red_flags=...)`, checked before the photo itself, so even a Retake), expert review (rule 4). The one-sentence reason names what was seen and what to do now: leave the building (D1 to D6; D5: not by those stairs); D7: keep everyone away, that area is red; D8: leave, switch nothing, call the emergency number and the gas or power company.
- The advice starts with the flag's step.
- "None of these" and "I don't know" say nothing: they never lower a level.

## Part A in the drawing
- Structural system: "What carries it?" (already asked).
- Floors added, open ground floor: "What happened?" (already asked, D188).
- **Short columns** (new): "Are some posts short?" after "What carries it?", when posts may carry the building (concrete frame, infill, or not known). Answers: low walls with a window strip above; on a slope, some posts much shorter; no. Either of the first two is a building sign.
- **Earlier damage** (new): "It was damaged before: cracks or worse" in "What happened?". A building sign.

Building signs raise the risk in the next earthquake once, together (`two_risks.py`, D165); short columns are a vertical irregularity in FEMA P-154 [117]. How much they raise is an assumption.

## Tests
`tests/test_red_flags.py`.
