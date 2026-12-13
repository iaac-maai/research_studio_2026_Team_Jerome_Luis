# Feature: Enrique's points as written rules (D164 to D168)

Status: 3 Dec 2026. From the call with Enrique Corres Sojo on 30 Nov 2026 (`docs/literature/enrique_followup.md`). The D158 questions asked these things; now the written rules in `src/triage/` use them. Every value is **illustrative until calibrated** with Enrique on the ~30 rated cases. Nothing here touches Retake or Expert needed: a low confidence still never becomes Category 1 (rule 2), and Category 1 is still earned (rule 3).

## D164: the element first (`risk_matrix_v3.json` "elements" role, `matrix.assess`)
Each element has a role:
- **Main** elements carry the building: column, beam, slab and load-bearing wall.
- **Secondary** elements carry only themselves: infill wall, and the new partition wall.

Rules:
- A crack in a **main** element gives **at least Category 2**.
- A crack in a **secondary** element goes **one step down** (never below Category 1). This lowering happens before the raises (location, warning signs, consequence), so those signs still count in full.
- Any doubt about the element stays on the main side. The element model's "wall" stays a load-bearing wall (`element/predict.py`), "doubt means column" (D52) is unchanged, and an unknown element is still Expert needed. In the app, only an expert's correction can make an element secondary.

Basis: EMS-98 [119], classification of damage to buildings of reinforced concrete, p. 16. Grade 1 has fine cracks in partitions and infills and "no structural damage". Grade 2 has cracks "in columns and beams of frames and in structural walls", that is "slight structural damage". The rule follows Enrique, the call of 30 Nov 2026. The one step down is an assumption.

On the result:
- the element is the card's first big line, for example "On a column: it carries the building";
- the expert sees the element and its role first.

## D165: two risks in the app itself (`src/triage/two_risks.py`)
Beside the level, never in place of it, the app gives two risks in written rules: **now**, for the normal use of the building, and **in the next earthquake**. Each is Low, Medium, High or Not known.

The risk now:
- Retake or Expert needed: Not known, and an expert decides.
- Category 1: Low.
- Category 2: Medium.
- Category 3: High.

The risk in the next earthquake starts from the risk now and only goes up:
- **+1** for a brittle failure mode (D167);
- **+1** if the crack is on a column;
- **+1** for the building's own signs (any one counts, once):
  - it stands on open posts or has shops with big glass at the bottom (a soft storey [117]);
  - it was built without an expert;
  - it has walls of brick or block with no posts [119];
  - floors were added;
  - it was damaged in an earthquake before;
  - it was damaged before, or some posts are short (D216);
  - a strong earthquake struck near the place before the photo (from the place and date, D215);
- **+1** when the hazard at the place is high or very high (GEM 2023, D215);
- **at least Medium** for a secondary wall, which can fall out of its frame (EMS-98 grade 3, "failure of individual infill panels" [119]).

An unanswered building question adds nothing here, but the expert's page lists it on the worse side (D158). The words are never "safe": "Low" is written as "Low, not zero". The expert's own two risks (D158) stay separate, and a disagreement with the app's two risks is shown as a flag.

Basis: Enrique (two risks, judged apart); FEMA P-154 [117] for soft storey and vertical irregularity; EMS-98 [119] for the vulnerability by building type. How many steps each sign adds is an assumption.

## D166: crack widths by material (`risk_matrix_v3.json` "material_bands")
- **Concrete** keeps the strict bands: under 0.3 mm, 0.3 to 1, 1 to 3, over 3 mm.
- **Masonry** (brick or block) gets looser bands: under 1 mm, 1 to 5, 5 to 15, over 15 mm. These follow the BRE damage categories (about 1, 5 and 15 mm), known only from secondary pages and not yet checked in the digest [122].
- The level for each band stays the matrix's own.
- Masonry is read only on walls (load-bearing, infill, partition). Masonry on a column or beam is Expert needed.
- The material must come from a confident source (`material_confidence` at least 0.8). The app does not yet have a material model, so it passes concrete, the strict side. The resident's "made of" answer (D158) does not loosen anything: it is only shown. Only an expert can choose masonry.

Basis: Enrique; BRE Digest 251 [122] (to read); FEMA 306 [93] also gives different limits by component and mode.

## D167: every crack type with a picture and its failure mode (`src/triage/crack_types.py`)
Each type in the matrix gets:
- a plain name;
- a small technical drawing (element outline and crack);
- its failure mode: **ductile** (it bends and warns before it fails), **brittle** (it can fail suddenly) or **not clear from a photo**;
- what it can mean.

**Shear counts as brittle**: diagonal shear and beam-column joint cracks. On a main element a brittle type gives **Category 3** at any width, so an expert confirms.

**The flat crack across a column** (`column_horizontal`, Enrique's question) can be any of three things, and a photo cannot tell them apart:
1. A **construction joint**, where one pour stopped. It is straight, at one height, all around the column, often at the floor or beam line. Mostly harmless. (Assumption, to ask Enrique.)
2. A **bending crack** from sideways load. It is fine and repeats up the column, mostly on one face (FEMA 306 [93]: flexural cracks run horizontally in wall piers).
3. **Sliding or crushing** near the top or bottom of the column. It is brittle and comes with an offset, spalling or bars showing (EMS-98 grade 3 and 4, "cracks in columns ... at the base", "compression failure" [119]).

Its failure mode is therefore "not clear from a photo". The matrix gives Category 2 under 0.3 mm and Category 3 from 0.3 mm, and the column's own +1 makes it Category 3 at any width: an expert confirms. The drawing shows all three. Shown on the expert's Crack tab ("Crack types and how they fail", the case's own type marked) and on the resident's card (the picture of its type and one line).

## D168: consequence in the rules (`src/triage/consequence.py`)
More people, or people who cannot leave on their own, are hurt more by the same crack. The rule raises the level **one step** (once, at most to Category 3) when the drawing says any of:
- the building is a **school, hospital or clinic**, or a place where many gather: place of prayer, big hall, market, mall or hotel;
- a floor is used for work or school, or for many people;
- **more than 20 people** sleep or work there;
- it has **5 floors or more** (floors plus underground).

Rules:
- An unanswered question raises nothing. The expert's page lists it on the worse side (D158).
- The raise never touches Retake or Expert needed.
- The raise comes only from the resident's own drawing, never from web or map data (rule 8: context never lowers, and here it does not decide either).

Basis: EN 1998-1 importance classes, schools III and hospitals IV [128] (sold, to check); FEMA P-154 occupancy [117]; Enrique. The thresholds (20 people, 5 floors) are assumptions.

## Order in `assess`
1. Photo usable.
2. Exposed steel.
3. Material.
4. Element.
5. Pattern.
6. Confidence.
7. Width, in the material's bands.
8. Base level.
9. Secondary element, one step down.
10. The column's raise, then the location's raise, then the warning signs.
11. Main element, at least Category 2.
12. Brittle type on a main element, Category 3.
13. Consequence, +1.

The reason names every step that moved the level.

## Tests (`tests/test_enrique_rules.py`)
- **D164 (element first):**
  - A main element is never Category 1.
  - A partition goes one step down, but never below Category 1.
  - Category 1 for a partition still needs a usable photo and a confident model.
  - The model's "wall" stays main.
- **D165 (two risks):**
  - The risk now follows the level.
  - Not known for Retake and Expert needed.
  - The earthquake risk never drops below the risk now.
  - Every sign only raises it.
  - The word "safe" never appears.
- **D166 (material widths):**
  - A 0.8 mm crack in masonry falls in a lower band than in concrete.
  - Masonry on a column is Expert needed.
  - An unsure material is still Expert needed.
- **D167 (crack types):**
  - Every pattern has a type, a drawing and a mode.
  - Shear is brittle.
  - A brittle type on a main element is Category 3.
  - The flat crack across a column names all three readings.
- **D168 (consequence):**
  - A school raises one step.
  - Unknown raises nothing.
  - It never touches Expert needed or Retake.
  - It never goes above Category 3.
