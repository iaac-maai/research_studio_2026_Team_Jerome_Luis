# Feature: two readers, the resident and the expert (D155)

Status: 2 Dec 2026. One app, two ways of saying the same result. The resident reads words; the expert reads numbers. Nothing here changes a level: the level still comes from the written rules in `src/triage/` (rule 5).

## The resident's phone: one verdict, in plain words (`src/app/verdict.py`)
After the photo, the first thing on the page is one card in the level's colour, with a sign for the level, so colour is never the only cue:

| Answer | Sign | Headline | Under it |
|---|---|---|---|
| Category 3 | ▲ | An expert must see this | Your case goes to an expert now. |
| Expert needed, shown as "Not sure yet" (D287) | ? | An expert will check it | The app is not sure from this photo, so an expert must check it. |
| Category 2 | ◆ | Check it again in a month | Simple steps now, then a new photo in a month. |
| Category 1 | ● | Keep an eye on it | Photograph it again in about 6 months. |
| Retake | ↺ | Take the photo again | The app could not read this photo. |
| Crack found, no level yet | ◌ | Crack found: one more photo | Photograph the whole column, beam or wall below. |
| No crack found | ○ | No crack seen in this photo | This is not a safety check. If you see a crack, photograph it closer. |

- **Width in words:** "about 0.5 mm wide" (one decimal, "under 0.1 mm" below it). The exact numbers, the ± and the angles stay for the expert and in "Details".
- **Why:** the rule's own one-sentence reason stays on the card, smaller, under "Why", so every output still carries its reason (AGENTS.md).
- **One thing to do now:** the first line of the advice (`triage/advice.py`, most important first), large. The other lines fold under "More advice (n)".
- **An expert must confirm** stands on the card for Category 3 and every referral (rule 4).
- Never "safe", never a clearance (rule 1): a test checks every text of this table.

## The measuring moment (D157, `src/app/measure_reveal.py`)
Above the verdict card, over the resident's own photo, about 3 seconds: a scan line sweeps down, the bank card's corners lock on (when there is a card), the crack is traced along its line, and the width counts up to the same rounded number as the card ("about 0.5 mm wide"; "≈" and "Estimated" when it comes from a door). A Replay button. It shows only what the app already found: no number or level is made there. "Reduce motion" shows the end state at once. The traced line is magenta, not a level colour. No traced crack: no animation.

## The expert's wall: the queue first, numbers in full (`src/app/second_look.py`)
- **Order:** the status strip, the level tabs with the queue, then the map, folded (it opens with a click). The expert's question is "what next", not "where".
- **Status strip:** open cases, waiting for an expert (Category 3 and Expert needed), over the time limit, exposed steel, measured in mm: large tabular numbers.
- **Level tabs:** larger, each with its sign and its count.
- **Rows:** a technical line in monospace under each case: widest width ± error, median, length, angle to vertical, model confidence, camera angle. Missing values say "—", never a guess.

## Look, both pages
- The level colours mean the level only. The signs above are added to every level pill (`theme.state`), for colour-blind readers and projectors.
- Small labels at least 12 px; muted text kept at WCAG AA contrast on its ground.

## Tests (`tests/test_verdict.py`, `tests/test_measure_reveal.py`)
- Every answer has a headline, a sign and a line, and none says "safe", "clearance" or "permit".
- The width in words rounds and never shows more than one decimal.
- Category 3 and Expert needed always show "An expert must confirm".
- A low-confidence result (Expert needed) never shows Category 1's words.
- Text is escaped.
- The moment's width is the card's width; its data cannot close the script; it stops for reduce motion.
