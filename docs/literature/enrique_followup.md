# Enrique Corres Sojo's call (30 Nov 2026): what to read for each point, and where it stands

Written 3 Dec 2026 (D158). Numbers point to `docs/sources.md`. "Found" means the source exists and was located; "read" means read. Most of the new ones are found, not yet read: read them before any number goes into the rules (rule 7).

| His point | Read first | Status in the app |
|---|---|---|
| Use the existing rapid-assessment forms | FEMA P-154 [117], P-155 [118], ATC-20 [103], AeDES [100], Nepal NSET/UNDP [127] | Their questions (type, storeys, occupancy, builder and code, soil, irregularities) are now drawings in the user app (D158) |
| Building typologies, a small library | GEM Building Taxonomy [120], EMS-98 vulnerability classes [119], World Housing Encyclopedia and "At Risk" [121] | "Which one looks most like your building?": 7 drawings (D158) |
| Size, not only floors | FEMA P-154 [117] | Front and side in steps (assumption: one step about 0.7 m), not to scale |
| Concrete core at stairs or lift | GEM taxonomy, lateral system [120] | "What is around the stairs or the lift?" (D158) |
| Brick or concrete | EMS-98 [119], BRE Digest 251 for masonry widths [122] | "What carries it?" (D148) and "What is the cracked part made of?" (D158) |
| Are other walls cracked | AeDES [100], ATC-20 [103] (damage spread over the building) | "Are other walls cracked too?" (D158) |
| Earthquake strength | EMS-98 short form [119], USGS Did You Feel It? [125] | Residents cannot know a magnitude; they can say what they felt: four drawings of the shaking (D158) |
| Country and earthquake code from the place | IAEE World List [123], GEM hazard map [124] | Who built it (expert or not) is asked; the country's code and hazard are a lookup for the expert on the wall. No table of our own yet |
| Consequence: people, essential building | EN 1998-1 importance classes [128], FEMA P-154 occupancy [117] | In the rules (D168): school, clinic or a gathering place, a floor of work or many people, more than 20 people, or 5 floors or more raise the level one step, once |
| Unanswered: the safe side | His own words | The expert's page lists every open answer with its worse reading (D158); it moves no level |
| Two risks: normal use now, next earthquake | His notes, section 2; EMS-98 [119] p. 16 | The expert's reading (D158), and now the app's own two risks by written rule (D165), on the resident's card and the expert's Crack tab; the table holds both, and a difference is flagged |
| Element first | EMS-98 [119] p. 16, read 3 Dec 2026 (`ems_98.md`) | In the rules (D164): main element at least Category 2, partition and infill one step down; the element first and big on the result |
| Shear is brittle | Elwood and Moehle [126] (not read), FEMA 306 [93] | In the matrix (D167): diagonal shear and joint cracks are brittle, Category 3 on a main element |
| Crack type → failure mode, per element | FEMA 306/307 [93, 95], EMS-98 [119], JBDPA via [97, 98], "At Risk" [121] | Every type with a drawing and its mode (D167, `src/triage/crack_types.py`); the flat crack across a column drawn as its three readings. FEMA 307, JBDPA and "At Risk" still to read |
| Width by material | ACI 224R [94], BRE Digest 251 [122] | In the matrix (D166): concrete 0.3, 1, 3 mm; masonry 1, 5, 15 mm (BRE from secondary pages, to check), on walls only and only when an expert sets the material |
| Informal settlements, the concept | La Milagrosa [129], Farahzad Tehran [130], self-built Latin America [131] | Context for the presentation; to read |

Read so far: EMS-98 damage grades (`ems_98.md`), FEMA 306 (`fema_306.md`). Not readable here: NSET/UNDP [127] (scanned, needs OCR). Sold: EN 1998-1 [128], BRE 251 [122], ACI 224R [94].

To check with him on the ~30 rated cases (D164 to D168): the one step down for a partition, the earthquake risk's signs, the masonry bands, the construction-joint reading of the flat crack, and the consequence thresholds (20 people, 5 floors).
