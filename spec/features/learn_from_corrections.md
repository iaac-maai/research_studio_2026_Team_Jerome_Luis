# Learning from the expert's corrections (D133)

**What.** On the expert's wall, "Done" saves what was drawn or removed and starts a retraining in the background.
A model is used only if it passes the gate below; else the app keeps the one it has. No model "never misses": the
gate shows what changed, in numbers.

## Saved on Done
- One folder per photo, `data/corrections/<photo id>/` (local, never committed): `photo.jpg` and `label.json` (drawn
  cracks and spalling, removed cracks). Saving again replaces it; a correction emptied with Undo is deleted.
- Only for TEST photos: a resident's consent covers showing the result to the experts, not training (rule 9). For a
  resident's photo the numbers are kept as before and the photo is not.
- The level does not change by itself (D119). What was corrected is shown again when the result is
  reopened, or when the same photo is sent again, whether or not a model passed the gate (shown only).

## Label
At the model's working size: what the model marks today, minus the removed cracks and the drawn spalling, plus the
drawn cracks. A drawn line is moved to the darkest path within 8 px, as a hand is never exactly on the crack. Pixels
around it, and pixels the model is unsure of (0.1 to 0.5), are ignored.

## Training (`src/segmentation/learn.py`)
From the model in use: 300 steps, each with 2 crops around corrections, 3 tiles of the original training set and 3 of
its crack-free tiles, so it does not forget or see cracks everywhere; batch statistics frozen. It never trains on the
validation or test sets. The new weights are then blended with the old ones (all new, 75, 50, 35, 20 %): the largest
share that passes the gate is used. As the validation set picks the blend, its number is a check, not a result to report.

## Gate, against v5 (thresholds illustrative until calibrated)
- validation F1 not more than 0.005 below v5's;
- share of crack-free validation tiles with a false mark (over 0.1 % of the tile) not more than 0.01 above v5's;
- the corrections are followed better than by the model in use: found share of the drawn cracks, and marked share of
  the removed cracks and spalling.

Passed: `models/unet_crack_learned.pt` (local) is written and the running app takes it under the GPU lock. v5 is never
overwritten; deleting the learned file goes back to it. `data/learning/status.json` and `history.jsonl` keep every run.

## Limits
- Better on a corrected photo is not evidence on a new one: that photo has been learned. A corrected photo is no
  longer a test photo and must be left out of the 76-case count (`learn.photo_id` tells which).
- Spalling on the close-up comes from SAM 3.1, which is not trained here. A drawn spalling is saved, and teaches the
  crack model not to trace a crack there; it does not teach the app to find spalling. A spalling model needs many
  drawings.
- `SECOND_LOOK_NO_RETRAIN=1` saves without retraining; `SECOND_LOOK_BASE_MODEL=1` uses v5 and leaves the learned file alone (for a demo).
