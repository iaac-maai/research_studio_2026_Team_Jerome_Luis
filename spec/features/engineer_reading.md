# Feature: Enrique's questions, for the resident and for the expert (D158)

Status: 3 Dec 2026. From the call with Enrique Corres Sojo on 30 Nov 2026: "measure the context, not more millimetres". Reading map: `docs/literature/enrique_followup.md`. Nothing here moves a level: the level still comes only from `src/triage/` (rule 5); these answers are context (rule 8).

## The resident: new drawings in the user app (`/?build`, `builder_art.js`, `builder.js`)
Each is one tap on a drawing, with "I don't know"; an unanswered one is kept as not known.

| Step | Question | Choices | Source |
|---|---|---|---|
| Building | Which one looks most like your building? | one house whose walls carry it; houses in a row; posts and beams with walls between (2 to 4 floors); on open posts at the bottom; tall block (5+); built bit by bit; one big hall | [117, 119, 120, 121] |
| Building | Who built it? | a company with an expert and drawings; a local builder without drawings; the family; the government or an aid group | [117, 123] |
| Building | Walk along the front / the side. How many steps? | under 5; 5 to 10; 10 to 20; 20 to 40; more than 40 (assumption: a step is about 0.7 m; not a measure) | [117] |
| Building | How many people sleep or work here? | up to 5; 6 to 20; 21 to 100; more than 100 | [117, 128] |
| Building, when more than one floor or a lift | What is around the stairs or the lift? | solid concrete walls; open; brick or block walls; outside; no stairs | [120] |
| Building, when an earthquake was tapped | How strong was the earthquake where you were? | felt, nothing fell; things fell off shelves; hard to stand, plaster fell; buildings near us badly damaged (our wording after the EMS-98 short form: assumption) | [119, 125] |
| Floor | What is the cracked part made of? | smooth grey concrete; red bricks; grey blocks; stone; earth; covered by plaster, cannot tell; wood or sheet | [119, 122] |
| Floor | Are other walls cracked too? (tap all) | the wall next to it or behind it; many on this floor; on other floors; outside walls | [100, 103] |

The answers travel with the drawing (`exportS`), are checked on the wall (`building_view.for_engineers`: known short keys only) and are shown on the expert's page. Since D165 and D168, `builder.answers` passes a few of them (use, people, floors, kind, bottom, builder, frame, past) to the written rules as `building`, without the place: the consequence raise and the two risks (`spec/features/enrique_rules.md`).

## The expert's page: open answers on the worse side (`building_view.worse_side`)
"If the resident cannot answer, assume the safe side": each open answer is listed with its worse reading (kind: posts and beams that may carry; material: concrete; builder: no expert; people: more than 20; size: large; floors: many above; stairs: no concrete box; other cracks: there may be more; earthquake: weak, so its cracks say more). Plaster counts as not known. Words only, assumption, to check with Enrique.

With a shared place, the page names where the expert looks up the earthquake code [123] and the hazard [124]. The app holds no country table of its own.

## The expert's reading (`src/app/engineer_reading.py`)
In the case window, in Enrique's order: does the crack fit how the element works; which element; does it carry the building; which damage mode; then the risk for normal use now and the risk for the next earthquake (low, medium, high, cannot tell). Saved under `data/engineer_readings/` (never committed), the newest per photo; "All readings as a table" downloads a CSV with the app's level beside, for the ~30 cases to send him. A missing answer is "Cannot tell", never low. Two "look again" flags from his rule of thumb: a main element read as low risk, and a shear crack read below high. They are flags, not corrections, and the app's level does not change.

## Tests (`tests/test_reading_d158.py`)
- Only known options pass; missing means "Cannot tell".
- Readings save, the newest per case wins, the CSV holds the app's level beside them.
- The two flags.
- The new answers pass the wall's check, bad ones are dropped, and they never reach `builder.answers`.
- The worse side lists exactly the open answers; plaster counts as open; the shaking only after an earthquake.
- The drawing asks every new question.
