# Weekly to-do

Newest week on top. Every Monday: tick what is done, move what is not into the new week, add the new week from `spec/constitution/roadmap.md`.
Owner: J = Jerome, L = Luis, C = coding agent (Claude). Fill in the blanks.
**Every week:** update the deck for Thursday's studio presentation, in the layout set on 26 Oct.

---

## Week 5: 23 to 29 Nov

### Done
- [x] Review of 26 Nov: the EPFL model comparison taken out of the README and docs (C, 26 Nov)
- [x] A spall is not a crack: found first, the crack cut out of it on both photos; the red layer is the traced crack (C, 26 Nov, D111)
- [x] Exposed steel is Category 3 straight away, on either photo (C, 26 Nov, D112)
- [x] The population reviewed case by case: no width guessed for real photos, steel before a far retake, wide patches, weak cases left out (C, 26 Nov, D113)

### To do
- [ ] Test the phone page with people who know nothing about buildings (protocol in `spec/features/evaluation.md`) (J, L)
- [ ] Meeting with the engineer, 27 Nov: is steel always Category 3? advice list, growth animation, zoom (J, L)
- [ ] Two spalls still painted as crack on the wall: a better spall model needs real labelled spalls (C)
- [x] Review of 26 Nov, rest of the list (L, 26 Nov, D115 to D124): millimetres only (door scale without a card), angles per segment against photo 2, layers and legend, corrections on the engineer's wall, questions and the knock, advice per level, the photo in steps, no author's names in the app, the engineer's map with time and place
- [ ] Best cases first on the wall (review of 26 Nov) (C)
- [ ] Our own photos with a bank card: without them the wall has no Category 1 or 2 (J, L)

---

## Week 4: 16 to 22 Nov (hackathon 16 to 20 Nov)

### Done
- [x] Luis's work merged into main: dark concrete look (D82), crack viewer with zoom, drag and loupe (D83), a sketch on each tip and no "Human in the loop" tag (D84), shape chips in the viewer (D85) (L, 18 to 20 Nov; merged by C, 20 Nov)

- [x] README rewritten in the order of a product page, with app screenshots on synthetic photos and a table of each AI part against the plain way (C, 21 Nov, D86)
- [x] The simulator always sends the team's two field photo pairs with a bank card first (C, 21 Nov, D87)
- [x] Every crack in a photo is traced and measured, not only the longest; each independent crack in its own colour in the viewer (C, 21 Nov, D88)
- [x] Autoencoder on sound concrete: heatmap and other defects (possible rust, dark patches) as separate layers in the crack viewer, shown only (C, 21 Nov, D89)
- [x] Six drawn showcase cases in every simulator run: several cracks, a gap, a network, branches, a hairline beside a wide crack (C, 21 Nov, D90)
- [x] Stronger crack tracing: two thresholds and SAM 3.1 extending the crack; no drawn photo paired with an unrelated one; illogical real cases removed (C, 21 Nov, D91)
- [x] Every SAM crack line counts once the model found a crack, minus straight edges: the branches of a network are traced (C, 21 Nov, D92)
- [x] Possible spalling from SAM 3.1 and written rules, unverified; every traced crack carried onto the element photo (C, 21 Nov, D93)
- [x] Real test set of 74 survey cases, reviewed by eye; the element photo traces every crack and spalled area inside the element's outline (C, 21 Nov, D94 to D96)
- [x] Element photo: cracks traced whole, not in dashes; only the element holding the crack; no red ring in the parts view (C, 22 Nov, D97, D98)
- [x] The crack read like an engineer, from Corres Sojo's thesis: opening and sliding arrows, ± 1 px width band, photo advice, growth since an earlier photo, "Read like an engineer" panel, arrows in 3D (C, 22 Nov, D99)
- [x] EPFL crack sets downloaded and checked (TOPO-Loss WILD, DIC, kinematics); crack model v5 trained on them replaces v4: 3 real cracks missed instead of 9 (C, 22 Nov, D100)
- [x] Growth beyond the measurement's error raises the level (C, 22 Nov, D103); the EPFL group's own model tried; it does a different job, not used in the app (D104)
- [x] Simulator sends every real case by default, field pairs first (C, 22 Nov, D101, D102)
- [x] README with real photos and real app screenshots only (C, 22 Nov, D105, D106)
- [x] Width rule checked against 14,198 hand-measured cracks: about 0.06 mm too wide, kept on the safe side (C, 22 Nov, D108, D109)
- [x] Exposed steel on the close-up: outlined, crack widths not used, never "No crack found" (C, 22 Nov, D107)

### Next
- [x] The close-up check no longer throws real cracks away: Retake 20 → 1 of 76, crack found 53 → 71 (C, 22 Nov, D110); still to check on our own phone close-ups (J + L)
- [ ] Check the sliding on real photos before it may set the matrix's `offset` sign (C, J)
- [ ] Upload models/unet_crack_v5.pt to GitHub Releases (C, when pushing)
- [ ] Send Corres Sojo the questions with a screenshot of his method running in the app (J)
- [ ] Close-up photos of real spalling, rust and damp, with the card, to test spalling and stain detection (J + L)
- [ ] Photos with real rust, damp and spalling to test the autoencoder's colour rules (J + L)
- [ ] Upload models/anomaly_ae.pt to GitHub Releases (C, when pushing)
- [ ] Joints between a door frame and plaster read as cracks (D88): decide whether to leave them out (J + L, C)
- [ ] Crack model on tiles of the full photo, so faint hairlines are not lost at 832 px (C, after a speed test)
- [ ] Main crack dropped as a straight edge on the sample photo (D51), seen in the crack viewer: decide whether to change the rule (J + L, C)
- [ ] Email to Enrique Corres Sojo: send the five questions (J + L, C drafts; moved from week 3)
- [ ] Real 3D scan of the crack surface (C; moved from week 3)

---

## Week 3: 9 to 15 Nov (studio Thu 12 Nov: full SDD constitution, first feature with tests, first MCP attempt)

### Done
- [x] About 10 test cases per risk tab: real Haiti cases first, synthetic ones only where the real photos never reach a tab; wall keeps 200 results (C, 12 Nov, D79)
- [x] Wall sorted by risk: Category 3, Expert needed, Category 2, Category 1; no quote, no statement tabs (C, 12 Nov, D78)
- [x] A result opens over the blurred wall, in a window beside the crack; no new page (C, 12 Nov, D77)
- [x] App in GitHub's look: white page, tabs with counters, cards, issue-style result page; no crack background, no animation, logo without its crack (C, 12 Nov, D76)
- [x] Crack model v4 in use: the reference thesis's building-concrete crack masks (Özgenel [49]) added; better on building concrete, slightly worse on pavement close-ups (C, 9 Nov, D48)
- [x] Old logo ideas removed (D47) (C, 4 Nov)

### Next (from 12 Nov night)
- [ ] Email to Enrique Corres Sojo on 17 Nov: send the five questions in `docs/literature/corres_sojo_questions.md` (J + L, C drafts)
- [x] Detailed drawing in 3D (stations, sections, width chart, tension direction), width and confidence heatmaps, enhanced view (C, 16 Nov, D81)
- [ ] Real 3D scan of the crack surface: short video around the crack with the card, photogrammetry (C, next)
- [ ] Stress map: Karamba3D model of the element once the engineering partner gives loads and materials; illustrative only (J + L, engineer)
- [x] Measurements on the photo itself: widest width, length, direction, scale bar, the card as scale (C, 16 Nov, D80; teacher's request)
- [x] Commit and push D76 to D81 (C, 17 Nov, 805c954)
- [ ] Restart the app (the wall empties), then resend the Haiti cases, the field-test pairs and the cases per risk tab (C)
- [ ] Finish the synthetic fill for Category 2 and Category 1: `py src/app/pick_by_level.py --fill-synthetic --tabs "Category 2" "Category 1"` (C)
- [ ] Crack type: a real field photo with a card is measured, but its pattern is not recognised, so it goes to Expert needed; the type rules are what keeps real cases out of Category 1 and 2 (C, J + L)
- [ ] Ultralytics installed `pi-heif` by itself on 12 Nov: keep or remove, and turn off its auto-install? (J)

### Before Thursday 12 Nov
- [x] Constitution refresh: mission unchanged; roadmap, tech stack and the AGENTS.md map brought up to date (C, 10 Nov)
- [x] First MCP connection built: `src/mcp_osm/`, spec and 68 tests (C, 10 Nov, D49). **Live check pending**: the public Overpass servers did not answer on 10 Nov; retry and record the result. Retried 11 Nov evening: the laptop's Python could not verify HTTPS certificates (fixed: `osm.py` now uses certifi); after the fix both overpass-api.de ("currently at capacity") and overpass.kumi.systems timed out. Second retry 11 Nov, about 19:00: all three public Overpass servers (overpass-api.de, overpass.kumi.systems, maps.mail.ru) failed even a one-node test query (502, 504, timeout), so the fault is on their side. **OpenStreetMap itself answered**: Nominatim reverse geocoding at once, and the official OSM API (`api/0.6/map`, bounding box of about 50 m) returned the test building with its tags (Basílica de la Sagrada Família, building=church, ODbL 1.0). **Done 11 Nov about 19:30:** the MCP server now falls back to the OSM API when Overpass fails (D72); live check through the MCP tool found the test landmark (`"via": "osm_api"`). Retry Overpass on 12 Nov morning: `python3 -c "import sys; sys.path.insert(0,'src'); from mcp_osm.server import building_at; print(building_at(41.40363, 2.17436))"`
- [x] Width check kit built: printed gauge with markers, `width_check.py`, 22 tests (C, 10 Nov, D50)
- [ ] **Take the photos for the width check:** print `docs/width_gauge/width_gauge_v2.pdf` at 100 % (check the 100 mm bar), about 10 photos of the gauge and about 10 real cracks with 3 photos each, as in `spec/features/measurement.md`, "Width check" (J + L; one hour)
- [ ] Run `py src/measure/width_check.py <photos> <truth.csv>` and read the report together; agree with the engineer what error the matrix can accept (C, J + L)
- [x] Element model, method B run on PHI-Net task 6 after a bug fix: not accurate enough alone (C, 10 Nov). Open: method A, slabs and beams, a rule for a hidden or unknown element for the engineer
- [x] Wall-ceiling line read as a crack: a written rule ignores a long straight line across the photo unless another crack is there; 9 tests (C, 10 Nov, D51)
- [x] Element model, second run: ConvNeXt-tiny, calibrated; column confidently wrong 20.5 % -> 4.9 %, 86 % right, 67 % answered; "doubt means column" rule written but barely acts (C, 10 Nov, D52)
- [x] Element and type in the app, first Category 1/2/3 after a field worker confirms; local branch `element-in-app`, not pushed (C, 11 Nov, D53)
- [ ] Test D53 on a phone: crack close-up with a card, then a photo of the whole element, then confirm as field worker (J)
- [ ] Element model file to a GitHub release before another laptop runs the app (D39) (J, when pushing)
- [x] Card finder took a window blind, then wall texture, for a bank card: card search only with the tick, and a card must stand out from the wall (C, 11 Nov, D56)
- [x] Scene check (close-up or not) in the app; dark patches are not cracks (C, 11 Nov, D54)
- [x] The app gives the category by itself; any doubt gives Expert needed (C, 11 Nov, D55)
- [x] Photo 2 gives place, size and spalling; ten logical simulated cases; spalling model (C, 11 Nov, D59 to D61)
- [x] Ten real two-photo test cases from the Haiti photos, same crack in both photos, both photos on the wall (C, 11 Nov, D62, D63)
- [x] Luis's work of 11 Nov merged into main: type without a card, position from the linked photos, true vertical, SAM 3.1 parts, capture visibility, OSM fallback; his decisions renumbered D65 to D72; where both built the same, both kept (C, 11 Nov, D73)
- [x] SAM 3.1 on Jerome's laptop (access granted, weights local, 11 Nov)
- [x] Same crack in photo 1, photo 2 and 3D: photo 1's crack carried by the link, every branch, the element's own outline from SAM (C, 11 Nov, D74, D75)
- [ ] Crack model marks electric cables as cracks (one Haiti case): add crack-free cable photos to its training (J + L)
- [ ] Haiti test cases: photo 1 is a 30 % crop, so it holds one crack of a network; try a larger crop (C)
- [ ] Record Ultralytics (AGPL-3.0, needed by SAM 3.1) as a decision against D9 (J + L)
- [ ] **Send the Haiti licence email now** (santiago.pujol@canterbury.ac.nz): until it is answered the Haiti cases stay on this laptop, never on GitHub, slides or the public link (J)
- [x] ~~Each crack in 3D, Grasshopper + wall viewer (D57)~~: dropped 7 Dec, no 3D model of the crack is needed (D204)
- [ ] Next: ask the element photo only when it can change the level; one video instead of two photos (hackathon); photos of crack-free frames, sockets and corners to teach the crack model (J + L)
- [ ] Retest D51 in the app with the wall-ceiling photo and a few real cracks; restart the launcher first (J)
- [ ] Decide the proposal of 10 Nov: a wide-view model (cracks, windows, elements), element classification and video (would supersede D30 in part) (J + L)
- [ ] Deck for Thursday's studio (J + L)

---

## Week 2: 2 to 8 Nov (midterm: submit Wed 5 Nov on Google Drive, present Fri 6 Nov)

### Done
- [x] Midterm deck, 12 slides, with Surfside and Rana Plaza as 3D animations (J + L, C, 31 Oct to 4 Nov)
- [x] App: QR on its own page (D37), wall link for a teammate, word mark from the deck cover (D38), "Share results" tick (C, 1 to 4 Nov)
- [x] Repo pushed with the app, model v3 and its results; README brought up to date (C, 3 and 4 Nov)
- [x] Width in mm with a bank card: card found automatically, camera tilt, width (widest and median), length; in the class app and on the wall's result pages (L, merged by C, 4 Nov, D41 to D46)
- [x] Deck fixes in Luis's copy: Surfside title "Documented in 2018. Collapsed in 2021.", "12 missed" no longer described with v1's analysis, "Share results" (C, 4 Nov)
- [x] PowerPoint with every animation as an autoplay video, one click per slide, speaker notes (C, 4 Nov; in Downloads, not in git)

### Before the submission (Wed 5 Nov)
- [ ] Choose the final deck (Luis's copy with the risk matrix) and finish the text (J + L)
- [ ] Decide: Rana Plaza slide stays or goes (J + L)
- [ ] Upload to Google Drive: the PowerPoint (animations as videos), the deck's HTML download and a PDF backup; README note asking professors to use the PowerPoint (J)
- [ ] Deck: the model slide and the app demo do not show the width in mm yet; add a line or a slide if wanted (J + L, C)
- [ ] Rehearse once against 7 minutes, with the animations playing (J + L)

### On the day (Fri 6 Nov)
- [ ] Start the app shortly before (`py src/app/launch.py`); keep the laptop plugged in and awake (J)
- [ ] Bring a bank-card-sized card (not the real bank card on stage: an old or loyalty card) for the live measurement (J + L)
- [ ] After the talk: QR full screen (`localhost:8501/?qr`), then the live wall (`localhost:8501/?wall`) (J)

### Open from week 1
- [ ] Calibrate the width: photograph known widths (printed 0.1 to 3 mm lines or a crack-width gauge) with the bank card and compare (L, C, 12 Nov)
- [ ] The "close-up of a surface?" check; pilot photos with a bank card (C, J + L)
- [ ] Request to a structural engineer (__)
- [x] Old logo ideas removed from `branding/` (D47) (J, C, 4 Nov)
- [ ] Decide what to do with the deleted `figures/01_pipeline.png` (still on GitHub) (J)

---

## Week 1: 26 Oct to 1 Nov (studio Thu 29 Oct: tree, data map, repo, first real-data test)

### Done
- [x] Segmentation tree, data map, repo, AGENTS.md (C, 24 to 25 Oct)
- [x] First test on real data: quality gate on crack-seg, Darbhanga, SDNET2018 (C, 25 Oct)
- [x] Plan aligned with the syllabus dates (C, 25 Oct)

### Professor's feedback (26 Oct): answer before contacting the expert
- [x] Pipeline v2 specified: material check, confidence on every result, engineer review, human-in-the-loop learning (C, 26 Oct)
- [x] Figures updated: pipeline, decision flow, matrix, tree, data coverage, timeline (C, 26 Oct)
- [x] Professor's update (27 Oct) answered in the specs: pipeline v3 with three scales S, O, P (PHI-Net), building risk score, monitoring, scale card, models identify material and element (C, 27 Oct)
- [x] Pipeline and segmentation tree figures redrawn to match (C, 27 Oct)
- [ ] Material model: concrete vs not concrete, first training test (C)
- [x] First model, day 1: PyTorch on the RTX 5080, crack data prepared and split by source photo (C, 29 Oct)
- [x] First model, day 2: U-Net trained, tested once on 721 unseen photos: 95.8 % of cracks found, 3.1 % missed, 2.9 % false alarms; overlays and a 53 s video in `data/results/segmentation/` (C, 29 Oct)
- [x] Class demo: scan a QR, send a photo, live wall (C, 30 Oct); try it once with a phone before class (J)
- [x] Model v3: brick false alarms 15 -> 0, missed cracks 17 -> 12 on the test photos (C, 30 Oct)
- [ ] "Close-up of a surface?" check before the model: whole scenes are read as cracks (C)
- [ ] First model, day 3: width in mm from the mask + `predict.py` (C); ~10 photos of real cracks with a ruler or scale card (J + L)
- [x] Reference thesis read; notes and proposed features in `docs/literature/corres_sojo_2024.md` (C, 26 Oct)
- [ ] State-of-the-art review based on the reference thesis (C drafts Wed 28 Oct, J + L correct)
- [ ] Engineer review screen mock-up and one-page pitch (C, Fri 30 Oct to Sun 1 Nov)
- [ ] Send the expert package to the professor (J + L, Mon 2 Nov)

### Before Thursday 29 Oct
- [ ] Open the repo on GitHub and check that the figures show in the docs and README (__)
- [ ] Read `docs/experiments/2026-10-25_quality_gate_first_test.md`; be able to explain the two findings: the resolution bug and the smooth-wall blur problem (J + L)
- [ ] Mon 26 Oct: set the deck layout and style once, as a template for every weekly presentation (feedback: it looks too AI-generated); restyle the figures to match (J + L, C)
- [ ] Thursday's slides in the new layout: tree, data map, first real-data test and its two findings (J + L)
- [ ] Decide who presents what on Thursday (J + L)

### Engineer (send early, replies take time)
- [ ] Send a dated request to a structural engineer: rate about 150 to 200 crack photos Category 1 / Category 2 / Category 3, at least 30 Category 3, by 20 Nov; put the scale card (or a coin) next to cracks in their own inspection photos (__)

### Data
- [x] Haiti 2010 Earthquake Database: 4,450 photos and the ratings of 183 buildings recovered from a broken download, run through the quality gate (C, 25 Oct)
- [ ] Email santiago.pujol@canterbury.ac.nz (subject "datacenterhub inquiry") to confirm the Haiti licence before using any photo in slides or training; ask about the Türkiye 2023 survey too (draft in the chat of 25 Oct) (__)
- [ ] Nepal 2015: download only the Nepal folder in a browser from https://datacenterhub.org/post-nees.html into `data/raw/nepal2015/` (__)
- [ ] Decide how many images to label by hand with the seven crack patterns, and who labels (J + L)

### Photos
- [ ] Set up the iPhone: Most Compatible (JPEG), grid on, Camera location off (J + L)
- [ ] Print the crack-width card (C makes the PDF)
- [ ] Width test at the desk: about 36 photos, 6 line widths x 3 distances x 2 lights (__)
- [ ] Pilot: about 30 cracks on public facades, 3 shots each, plus about 6 deliberately bad shots (`spec/features/photo_protocol.md`) (J + L)
- [ ] Run `py src/pilot/prepare.py <phone folder> data/pilot/photos` and fill `data/pilot/labels.csv` (__)

### Decisions to take
- [ ] One material for the hackathon beta: brick or concrete walls (J + L)
- [ ] Building-data source for the first MCP connection (due 12 Nov) (J + L)
- [ ] Five or six crack patterns (`spec/decisions.md` D1) (J + L)

### Midterm (submit Wed 5 Nov, present Thu 6 Nov)
- [ ] Outline of the midterm deck in the new layout, reusing the content of figures 01 to 09 (__)
- [ ] Problem & data brief: answer the syllabus questions (where is the problem, what data, what AI can generate, limits, who is affected) (__)

### Repo (coding agent)
- [ ] Crack-width card PDF and one-page field sheet for the pilot (C)
- [ ] Sample-size rule ("rule of three") in `spec/features/evaluation.md` (C)

---

## Coming up (from the roadmap)
- **Week 2, 2 to 8 Nov:** midterm (5/6 Nov); pilot photos labelled; quality gate retuned on phone photos; label mapping to the patterns.
- **Week 3, 9 to 15 Nov:** first feature with tests against the baseline (scale card + width with its uncertainty); first MCP: OpenStreetMap building data (12 Nov).
- **Week 4, 16 to 20 Nov:** hackathon, beta version end to end on pilot photos.
