# Feature: the score of the crack assessment matrix v1.1 (`spec/features/score_matrix.md`)

Status: in the app since 8 Dec 2026 (D219). Code: `src/triage/score.py`, called by `app/core.py` `level_for`. Tests: `tests/test_score_matrix.py`.
Source: "Second Look · Crack Assessment Matrix v1.1" (Jerome Eid and Luis Wulf, IAAC, Dec 2026; the sheet in `docs/matrix/Second_Look_Assessment_Matrix_v1.1.pdf`), merged from FEMA 306 [93], JBDPA [98], AeDES [100], ATC-20 [103], EMS-98 [119] and BRE Digest 251 [122]. Every point value and threshold is our proposal, **illustrative until calibrated** on 30 expert-rated cases and with Enrique Corres Sojo.

## Decision order
1. **Gates first** (AGENTS.md rules 2 and 3): any red flag gives Category 3. An unusable photo gives Retake. Exposed steel gives Category 3 (D112). An unclear material, an element the model is unsure of, or a model confidence under 0.8 gives Expert needed. **No measured width** (no bank card): S = 1, as the matrix says, and the category it adds up to, always marked "estimated" (in the reason, on the triage and on the resident's card); an estimated Category 1 becomes Expert needed (rule 3, D220).
2. **Score = E + M + S + C.** 0 to 3 is Category 1, 4 to 5 is Category 2, 6 or more is Category 3.
3. **Overrides:** E = 3 and M = 3 gives at least 3. E = 3 and S ≥ 1 gives at least 2. E = 0 gives at most 1. **Last (D237):** if E, M or S is 0, at most Category 2, also after E = 3 and M = 3; the reason names the part ("not Category 3 because S is 0"). C at 0 or below does not hold a case back (D248): C is 0 whenever nothing is known about the building, and not knowing must never lower a level (rule 2).
4. **Unknown answers:** each "I don't know" is scored at its best and its worst. If both give the same category, it is shown; if not, the result is U, "Expert needed". The doubt is read before the rule of a part at 0 (D237): a best and a worst case that differ stay U even when that rule brings both to Category 2.
5. **Two risks:** the risk now is the score without the hazard modifier; it is Category 3 only if E = 3 and (S ≥ 2 or M = 3), or a red flag, and at most Category 2 for a corrosion crack along a bar without spalling. The next-earthquake risk is the full score, and the app's level is this full score.
6. A width estimated from a door (D116) is marked "estimated" the same way and never gives Category 1 (rule 3).

## Where each part comes from in the app
| Part | Matrix question | In the app |
|---|---|---|
| E | C1 element | The element model on photo 2. A wall is resolved by "What carries it?" (A3): brick, stone, earth or solid concrete walls give load-bearing (3); "posts with blocks between" gives infill (1); anything else is scored 1 to 3. |
| M | C4 pattern | The written pattern rules (`pattern_rules.py`), with the table per element. Spalling on a column makes a horizontal or along-bar crack 3. No pattern or no row for the element: 0 to 3. A diagonal crack on any wall stays 3, also on infill, until an expert's levels say otherwise (D224). Spalling on a column makes M at least 1 (D225). "Spalling with exposed bar" needs a bar seen; spalling alone raises S only (D223). |
| S | C2, C5, C6 | The measured width (upper end), concrete scale 0.3, 1, 3 mm, masonry scale 1, 5, 15 mm (walls of brick, block, stone, earth or infill; an unknown wall both). Offset (new question after the photo): +1 a little, +2 clearly. Spalling makes S at least 2, exposed bars 3. Capped at 3. |
| C change (C from −1 to +3 in all, D278) | C7 to C10 | More cracks elsewhere ("Are the other walls and columns OK?", asked first, D294) +1. Longer or wider since first seen +1, or growth measured between two photos +1. Doors stick +1. Cracking sounds (new question) +1. There before the earthquake and unchanged −1. |
| C context (at most +3, D301) | A and B | Weighed, not added (D301): each question before the photos gives one weight, -1 to +3, and the context is the weight most of them give (a tie: the higher; three or more at +3 give +3; 0 does not vote). The questions: hazard, next earthquake only (high seismic hazard or aftershocks at the place and date, D215; soft, wet or filled ground or the edge of a drop, A13); built before the country's seismic code or not known (`seismic_codes.json`, 1980 elsewhere, assumption); built without an expert (A9); overhang or tower (A11); many people (a public use, more than 20 homes, A10); past changes (floors added, ground floor opened up, heavier use, a wall removed); other cracks (+1, or +2 for many or on other floors); the crack's floor (ground or first +1, top -1). **More than 5 floors makes the context 3 by itself**, and touching the next building is named with it (D300, Enrique). |
| Red flags | D1 to D8, A19, sagging | The red-flag question (D216). Also "How is it now?": it leans (D1), the ground or one side went down (D6), pieces fall off (D7). A sagging beam, floor or ceiling after the photo is D2. |

No points: what carries it (A3) except for resolving a wall, earlier damage, fire, flood, explosion, repaired, the touching neighbours, the floor and the side of the crack (C3), damp. The earthquake's strength (B1) is no longer asked: it comes from the place and the date (D215, D219).

## Not done
- Short columns (A7) and the building type (A1) are not asked, as in the matrix.
- "The same pattern on many elements" with E = 0 → U: the app has no E = 0 (plaster only) answer.
- "Building = the highest category of all its cracks": each photo gives one level from its widest crack; the wall's building view shows every case.
- Cracking sounds and the offset are asked after the photo only, not in the drawing.

## Acceptance
- The worked examples of the matrix give the matrix's total, and its category: the column and the load-bearing brick wall with C 0 (7 points) give 3 (D248) (`tests/test_score_matrix.py`).
- E, M or S at 0 keeps any score out of Category 3; a red flag or exposed steel is still 3; an unclear crack type is still U.
- An unknown wall type, diagonal, 2 mm, gives U; with the frame answered it gives 2 (infill) or 3 (brick).
- No reason contains "safe", a clearance or a permit.
