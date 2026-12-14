# The expert confirms: "To review" and "Confirmed" (D227)

## Why
AGENTS.md rule 4: an expert confirms every Category 3 and every referral. The wall let the expert correct a crack
and give his own reading (D133, D158), but a case he had checked stayed among the others, and nothing showed what he
had confirmed. Each confirmation is also an expert's level for that photo: the best data to score and correct the
written rules (D222).

## What it does
1. **Two views of the wall**, as a switch under the title, above the globe: **To review (n)** and **Confirmed (n)**.
   - To review: the cases the expert has not confirmed, with the app's level, on the same tabs as before
     (Category 3 and Expert needed first: they must be confirmed).
   - Confirmed: only the cases he confirmed, on the same globe and tabs, placed by **his** level.
   - The link keeps the view (`?wall&view=confirmed`), and it combines with `&set=real` and `&set=demo`.
2. **In each case**, a panel at the top of the case window:
   - To review: the app's level, his level (Category 1, 2 or 3; the app's own level is chosen at first when it is one
     of them) and one sentence why. The sentence is needed when his level differs from the app's. The button says
     **Confirm** when the levels agree and **Correct and confirm** when they differ. The case then leaves "To review"
     and appears in "Confirmed" under his level.
   - Confirmed: his level, the app's level beside it, a mark when he changed it, his sentence, and **Undo**, which
     sends the case back to "To review".
3. **Kept on this laptop only**: one line per confirmation or undo in `data/engineer_readings/confirmed.jsonl`
   (never committed, rule 9), keyed by the photo (the same id as the expert's reading, D158), so a confirmation
   survives a restart of the app.

## What a confirmation teaches (D228)
- **The crack model.** On the expert's wall each edit in the crack viewer (a crack removed, one drawn, spalling drawn)
  goes out as a draft. "Confirm" saves the draft with the case and starts the crack model's retraining, as "Done"
  does (D133): one click. The new model is used only if it passes the gate; only photos that may be used for training.
- **The element model.** The panel asks "Which element is it?" (column, beam, wall that carries the building, wall that
  carries only itself, slab, not clear; optional). It is kept with the confirmation and as a training label
  (`src/element/labels.py`, `data/element_labels/`): wall for both walls, others for a slab, none for "not clear".
  Photo 2 without marks is saved beside it only for cases that may be used for training (rule 9). The element model is
  retrained in a batch, by a command, once there are enough labels with a photo (30, illustrative), behind a gate;
  never one confirmation at a time. The batch command is not built yet.
- **The level is never learned** (rule 5): the expert's levels show where the written rules disagree with him, and
  a person changes the rule (D222 to D225).

## Rules
- The app's level is never changed: the expert's level is kept beside it (rule 5).
- The expert gives a category, never "safe", a clearance or a permit (rule 1).
- Retake and "Expert needed" are not his choices here: he is the expert, and a photo that cannot be read stays a Retake.
- Nothing about the resident changes yet (see Next).

## How it looks (D273, 14 Dec 2026)
The open case in the wall's own style: the bar with the name and the case's category stay on screen; four tiles with a
drawing each (element, crack type, width on its scale, how sure the model is); "Your category" as three cards, the
app's answer marked; a changed category asks "What was wrong?" with five things to tap or words (one of the two is
needed); then one of four at a time: risk matrix, building, heatmaps, details. The matrix has one row per part with the
points to tap; changing them moves the category. D272: when the expert takes a crack away, the widest point on the card
follows, also before "Done"; the level does not. `src/app/case_panel.py`, `src/app/edits.py`; tests
`tests/test_case_panel.py`, `tests/test_edited_card.py`.

## Next (not built)
- The resident's page says "An expert confirmed: Category N".
- The confirmed levels feed the checking set (`src/experiments/fair_levels.py`) as expert levels.
- The batch retraining of the element model from the labels, with its gate.
- Several experts, each with a name and his own "Confirmed".

## Tests
`tests/test_confirm.py`: save, newest wins, undo, a changed level needs a sentence, only Category 1 to 3 accepted,
the two views split the wall's entries.

Element (D275, 14 Dec): its own button beside the risk matrix, the heatmaps and the building: the whole element and its parts side by side, large, and the knock's sound. "All the numbers" is one small line at the end.

## What can be clicked (D285, 14 Dec 2026)
- Information is plain text. A box with an icon can be clicked; the blue marks it, or marks what is chosen.
- Under the category, one line says how many things are missing or not clear and names them (`src/app/missing.py`). The case's row in the list shows the count. Words only, no level.
- Left of the photo: Look (V), Remove (E), Draw crack (B), Draw spalling (S), Undo (Ctrl+Z). Right: zoom, fit, layers (L), photo only (F: the original photo, nothing drawn on it; again to bring the marks back).
- Over the photo, one line says what to do with the chosen tool, and "Save & learn" lights up with the number of changes. What can be clicked lights up under the mouse.
- Under the photo, the width graph is a slider in the colours of the crack.
- The main button is "Case done: Category N"; without a category it says "Click a category first".
- The matrix under the pointer is as wide as the case, never cut by the screen.
Tests: `tests/test_missing.py`, `tests/test_crack_view.py`, `tests/test_case_panel.py`.
