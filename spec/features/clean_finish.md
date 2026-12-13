# Feature: the clean finish of the three pages (D159 to D161)

Status: 3 Dec 2026. Look and flow only: no level, rule or threshold changes (rule 5).

## The 3D stairs (D159, `builder.js`)
Before: one blue box from the lowest to the highest floor, drawn after the whole building, so it sat in front of the walls, and it kept its place when the upper floors were smaller. Now each floor draws its own flight: up one half, a landing, back along the other half, drawn before that floor's walls so they show through them. The stairs are one shaft in one place; a floor that does not hold their middle (a smaller upper floor) has none. When the resident said "solid concrete walls" or "brick walls" around them (D158), that box is drawn on each floor. The plan draws the same box.

## The wall's pictures come in as you scroll (D160, `theme.REVEAL_*`)
As on the reference portfolio (nachomonereo.com, a Cargo site: "scroll transition fade"): a picture below the screen waits 40 px lower and clear, and rises and fades in when it scrolls into view (transform 1 s, opacity 0.8 s, ease-in-out). Cards, rows, the case's photo and the parts of the case window. On screen at load: shown at once. Once shown, it stays shown when the wall refreshes every 8 s. "Reduce motion": no movement.

## The photo page (D161)
- One front door: "Show your building first" (to `?build`) or "Just the photo".
- The wait: the resident's own photo with a scan line and the app's steps in order (photo, card, crack, width); the steps light up on a timer, they do not claim progress. The same for the element photo.
- Three steps on top of the result: crack photo, questions, whole element.
- Retake: three pictures of a good photo (closer, a card beside it, only the wall).
- The crack on every photo the app draws is magenta (#ff2d95), as in the measuring moment: red stays for Category 3.

## The user app (D161)
- A short path (about 15 screens): place, street, kind, builder, floors, people, what carries it, stairs, what happened, the shaking, how it is now, the floor, the room, the material, other cracks, the crack's place. "Tell us more (about 5 minutes)" on the last card asks the rest.
- A hint under the steps questions; after "Now photograph the crack" the page moves to the photo part.
- The D158 drawings checked in dark mode: people stand on the ground, plaster stays light.

## The expert's wall (D161)
- The case window in tabs: Building (when drawn), Crack, Your reading (✓ once saved), 3D.
- The reading as compact buttons; nothing chosen is "Cannot tell".
- "✓ RATED" on rows and cards, and "Rated by you" in the status strip.
- DEMO and TEST in a dashed neutral outline: they are not levels and wear no level colour.
- "No cases yet" when the wall is empty; each page its own tab title and the scan-frame icon.

## Not done
Other languages (to decide); the app's name (Second Look or Mira, to decide); a check on a real phone and the projector.

## Tests (`tests/test_clean_finish.py`)
The stairs as one shaft; the reveal's timing and reduce motion; the wait's steps, escaped, claiming nothing; magenta; the step strip; the short path keeps what the expert needs; no level colour on DEMO or TEST; the icon.
