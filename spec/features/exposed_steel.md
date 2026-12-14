# Exposed steel on the close-up (D107)

## Why
Jerome, 22 Nov, on a real case: a column whose cover has fallen off, a vertical bar and a stirrup in the open. The app traced "cracks" along the stones and the stirrup's shadow, put the widest point on the stirrup, and did not say what mattered: the steel is exposed. The spalling rule of D93 needs sound wall around the broken area, and here the whole close-up is broken concrete.

## What it does
1. **SAM 3.1 looks for exposed steel on photo 1** (`src/element/steel.py`), asked for "rebar", "exposed rebar" and "rusty steel bar". Seen when one answer scores at least `CLOSE_MIN_SCORE` 0.35 (D251; 0.5 before, and still 0.5 on the element photo) and covers at least `MIN_SHARE` 0.2 % of the photo (illustrative, chosen by eye on 100 real close-ups, see Evidence). "Steel bar" is not asked: it also finds railings and gates.
2. **When steel is seen:**
   - the reason says so in one sentence, and the crack viewer outlines the steel (a "Steel?" chip, its own colour, like the other defects);
   - the traced crack lines may follow the steel and the broken concrete, so their widths are not used: the width is reported as not measured, and the level gets no width. D264: with a card, a crack that does not touch the steel (its outline grown a little) is measured; a line that touches it is left out whole, and with many bars nothing is measured;
   - the type is "spalling with exposed bar" (the matrix pattern `spalling_exposed_bar`). Since D223 only a bar seen gives this type; spalling alone raises S to at least 2 in the score and keeps the crack's own type.
3. **The level (D112, 26 Nov):** exposed steel is Category 3 straight away, whatever the crack looks like; the crack is not needed. It is a written rule in the matrix (`src/triage/matrix.py`, `assess(..., exposed_steel=True)`), checked right after the photo is found usable, so an expert confirms every such case (rule 4). Steel counts on the close-up, or on the element photo when it lies inside the element's outline (a window grille or railing outside the element does not count). Exposed steel never lowers a level. Reason (the review of 26 Nov): visible bars mean the concrete cover is gone, which is critical whatever the crack looks like.
4. Without SAM 3.1 on the laptop nothing changes and nothing is claimed.

## Evidence (`src/experiments/exposed_steel_eval.py`, 22 Nov)
On the 100 real close-ups (field pairs, survey cases, EPFL buildings), reviewed by eye: about 15 show exposed bars clearly; the rule finds them, the column of Jerome's example included, and raises no false alarm on the others (painted stripes, a drain pipe, a window grille and a gate scored under 0.5 for the three prompts). It misses about 8: bars under rubble, thin or in deep shadow. One reviewer, no second opinion: an assumption to check on more photos. The spalling model of D61 was also run on the close-ups and not used: it scores ordinary peeled plaster as high as broken concrete.

## Limits
- A bar seen through a narrow crack, or under dust, is often missed.
- A metal frame, pipe or grille very close to the wall may still be taken for a bar: shown as "Steel?", never as certain.
- Shown as "possible" until an expert has reviewed more cases.

## Tests
`tests/test_exposed_steel.py`: a high-scoring bar answer is seen, a low one or a speck is not, "steel bar" answers are ignored, no SAM means not known; when steel is seen the width is not used and the type is spalling with exposed bar.

## Many weak bars (D137, 29 Nov)
Bars under dust or bent in rubble score under 0.5 one by one, but many at once. When the whole close-up shows no clear bar, SAM 3.1 is asked again in 13 enlarged, overlapping tiles (2 x 2 and 3 x 3): at least 25 bar answers of at least 0.3, outside windows, grilles, railings, gates, pipes, chairs, cables and doors, are exposed steel. About 4 s more per photo. Close-up only. By eye on 157 real close-ups (88 reviewed, 69 not used before; the threshold was chosen on all of them): 3 more photos with bars found (40, 45 and 53 answers), no false alarm (most without visible bars: 19). Still missed: single bars under dust or rust (at least 6 of the 88). Not fixed: the first rule (0.5 on the whole photo) also takes a pipe, a steel prop and a door frame for bars (3 of the 157), so Jerome's "steel is Category 3" over-warns there.

A pipe (D279, 14 Dec): an outline SAM calls a bar weakly and a pipe at least 0.3 surer, on the same area, is the pipe. Steel that lies less than 40 % on the element is not the element's (D276). Both illustrative until calibrated.
