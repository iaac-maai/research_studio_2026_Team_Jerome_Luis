# Questions and the knock (D120)
- After photo 1, one question at a time, each with "I don't know". 12 questions in `src/app/questions.py`.
- Where the crack sits (side, floor, floors above, element, window or door corner, junction): context and training data.
- Signs the matrix knows: sticking doors, earthquake, added floors, damp, sagging. A "yes" sets the sign (raises only). "Changed since": context; the growth sign needs two measured photos.
- Answers are kept with the result and on the wall for the expert.
- Knock: a recording next to the crack; pitch (Hz), ringing (ms to −20 dB), number of knocks. The sound is not kept. No hollow or solid reading until experts label knocks.
- "How sure is the app today": measured numbers only.

## Asked in the drawing first (D169)
With a drawing (`/?build`), every question here is answered before the photo, by taps on pictures (`builder.crack_answers`, `builder.answers`):
- side, floor, floors above and added floors come from the room, the floor and the floors;
- on, near_opening and near_joint come from the steps "What is the crack on?" and "Where does the crack start?";
- sticking, water and sagging come from "Near the crack, do you see any of these?";
- changed and earthquake come from "Since you first saw the crack".

After the photo only the open ones are asked ("n already answered in your drawing"), and none when all are answered. "I don't know" in the drawing stays "I don't know"; a step not reached is asked after the photo. Tests: `tests/test_questions_in_drawing.py`.

D219 (8 Dec 2026): two questions after the photo, from the matrix v1.1: "Has one side of the crack moved against the other?" (No, A little, Clearly: S +1 or +2, C5) and "Have you heard cracking sounds?" (+1, C10). They are not in the drawing. Since D219 the answers count in the score (`spec/features/score_matrix.md`), not as the matrix v3's warning signs.
