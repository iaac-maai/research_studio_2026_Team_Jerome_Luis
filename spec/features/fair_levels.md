# Feature: the checking set and its fair levels (D222)

Status: page and scoring built 7 Dec 2026; fair levels to be given by the team.

## Why
On 7 Dec the six demo cases showed the same mistakes again and again: widths read on broken edges, spalling named "exposed bar" with no bar seen, damp and peeling paint read as spalling, a wall assumed to carry the building, building answers left out. Fixing photo by photo would only fit those photos. Every fix must be a general rule, and must be measured on photos it was not tuned on.

There is no expert-rated set yet (`evaluation.md`). Until there is, the team gives a **fair level** for each photo. It is the team's reading, never an expert's, and it is said so wherever a score is shown.

## The set
- The team's field pairs with a bank card (`data/field/team/pair_N_crack.jpg` and `_element.jpg`): the only photos where the width is measured.
- The close-ups of the 2010 Haiti survey photos in population B and in the test set (D94), with the whole photo as photo 2. No bank card: the app gives no width (D113).
- Local only (`data/private/fair_levels/`, ignored by git): the photos are never committed (rule 9).
- Every case has a fixed id. Half the cases are for **fixing** and half for **checking**, by a hash of the id, set once and never changed. Fixes are made while looking only at the fixing half; the checking half judges them.

## The page (`py src/experiments/fair_levels.py page`)
One local page, `data/private/fair_levels/index.html`, opened in a browser. The app's own output is not shown (blind). For each case: photo 1, photo 2, and:
- **Fair level:** Category 1, Category 2, Category 3, Expert needed (cannot tell from the photos), Retake (photo unusable).
- **What is on it** (any): a real crack; fallen plaster or paint, no concrete; broken concrete (spalling); steel bars showing; rust stains; damp, stains or peeling paint; a crack along a joint (column and wall, wall and slab); several cracks.
- **The element:** column, beam, wall that carries the building, wall that carries only itself, slab, not clear.
- A note.

Each person types their name; the answers stay in the browser and download as `fair_levels_<name>.json`. Keys 1 to 5 pick the level, arrows move between cases.

## The score (`py src/experiments/fair_levels.py score`)
Runs the app's own pipeline (the same as a resident's case through the test inbox) on every case, and compares its level with the fair level, with `src/triage/evaluate.py`:
- share of cases on the fair level;
- missed Category 3 (fair Category 3, app Category 1 or 2): must stay 0 (rule 2);
- over-cautious (app higher than fair) and false all-clear (app Category 1, fair higher);
- referral rate.
Reported apart for the fixing and the checking halves, and for the cases with a bank card. When two people disagree on a case, it is listed and left out of the score until they agree.

A fix is kept only when the checking half improves and no Category 3 is missed.

`run --frames` answers "What carries it?" as a resident would, from the team's element on the page (a wall that carries only itself: "frame with block infill"); it uses the team's own reading, so it is reported apart.

## Results (8 Dec 2026, Jerome's fair levels on 96 cases)
| App | Same level, all | Same level, checking half | Too high | Too low | Missed Category 3 |
|---|---|---|---|---|---|
| Before (risk matrix v3) | 31 (32 %) | 16 of 44 (36 %) | 4 | 0 | 0 |
| Score matrix v1.1 (D219, D220) | 39 (41 %) | 21 of 44 (48 %) | 13 | 0 | 0 |
| Spalling is not steel (D223) | 35 (36 %) | 18 of 44 (41 %) | 2 | 1 | 1 |
| + a spalled column is never cosmetic (D225) | 45 (47 %) | 23 of 44 (52 %) | 5 | 0 | 0 |

The rest are mostly Expert needed: cases without a card, and walls whose kind (infill or load-bearing) is not known. Tried and not kept: the infill row (diagonal M 2) when the wall is infill (three fair Category 3 infill walls became Category 2, D224); a lower threshold for the steel check (one field case would become steel, D223).

## Limits
- Ten measured cases is few: more field pairs with a card make the width checks stronger.
- The fair levels are the team's, not an expert's: an expert checking even a part of them makes the score credible.
- Haiti 2010 is earthquake damage: it fits the concept's buildings but not slow ageing.

## Tests
`tests/test_fair_levels.py`: fixed ids and the split, merging two people's answers (agree, disagree, missing), the score on a small made-up table.
