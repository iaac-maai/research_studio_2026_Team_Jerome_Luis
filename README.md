<p align="center">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/images/logo_dark.png">
<img src="docs/images/logo_light.png" width="440" alt="Second Look: the word mark, the two O's of Look drawn as two small cyan scan frames with a crack between them">
</picture>
</p>

<p align="center">
Crack triage for ageing concrete homes, from two phone photos<br>
Jerome Eid, Luis Sebastian Wulf<br>
IAAC MaAI · Research Studio "Operable Futures" · 2026/27 · Stage 4, Operation and End-of-Life
</p>

<p align="center">
<a href="src/segmentation/"><img alt="Crack model in PyTorch" src="https://img.shields.io/badge/crack_model-PyTorch-0a0c0f?style=flat-square&logo=pytorch&logoColor=white"></a>
<a href="src/segmentation/sam_extend.py"><img alt="SAM 3.1 by Meta" src="https://img.shields.io/badge/tracing-SAM_3.1-0a0c0f?style=flat-square&logo=meta&logoColor=white"></a>
<a href="src/anomaly/"><img alt="Autoencoder on sound concrete" src="https://img.shields.io/badge/heatmap-autoencoder-0a0c0f?style=flat-square&logo=pytorch&logoColor=white"></a>
<a href="src/measure/"><img alt="Measurement with OpenCV" src="https://img.shields.io/badge/width_in_mm-OpenCV-0a0c0f?style=flat-square&logo=opencv&logoColor=white"></a>
<a href="src/app/"><img alt="App in Streamlit" src="https://img.shields.io/badge/app-Streamlit-0a0c0f?style=flat-square&logo=streamlit&logoColor=white"></a>
<a href="src/app/world_map.py"><img alt="The globe in MapLibre GL" src="https://img.shields.io/badge/globe-MapLibre_GL-0a0c0f?style=flat-square&logo=maplibre&logoColor=white"></a>
<a href="src/mcp_osm/"><img alt="Building data over MCP from OpenStreetMap" src="https://img.shields.io/badge/MCP-OpenStreetMap-0a0c0f?style=flat-square&logo=openstreetmap&logoColor=white"></a>
</p>

Residents of old concrete buildings see cracks every day but cannot tell a harmless one from a warning sign, and experts are too few to look at them all. Second Look connects the two. The resident shows the building, answers a few short questions and photographs the crack with a bank card beside it. The app measures the crack in millimetres, written rules give it a level, and the case appears on an expert's wall, where the expert checks it, corrects it and confirms it. It never says a building is safe.

<p align="center"><b>The model measures, rules decide, an expert confirms.</b></p>

![One case on two screens, one minute: on the left the resident's phone finds the building, answers the questions and sends the two photos of the crack; on the right the expert's wall on a laptop receives the case, flies down from the globe to the building, opens it and reads the crack, its width, how it moved, the risk matrix, the element and the building](docs/images/video_phone_and_expert.webp)

<sub>One case, one minute, both screens at once: the resident sends it, the expert opens it from the globe and reads it. A column from the team's own field visit in Barcelona, shown at a demo place in Paris, a two-floor building like the one in the photo (D254, D299). The card beside the crack is a real bank card, shown here with the IAAC card's face at the same size and place, so the scale in mm is unchanged.</sub>

## The problem

Residents of old buildings see cracks every day but cannot tell a harmless one from a sign of structural failure, and experts are too few to inspect every building.
Tripoli, February 2026: two blocks collapsed on 8 February (14 to 15 dead, per AFP and Reuters), and 114 buildings were ordered evacuated.

## The resident's app

<table>
<tr>
<td width="34%"><img src="docs/images/video_resident.webp" alt="The resident's app on a phone: the crack, the logo, the building found from above on the map; the questions as drawings: floors, other cracks, the crack's floor, inside or outside; the two photos taken in the page, the crack with a bank card then the whole column; the answer, Category 2, check it again in a month, about 5 mm; the case sent to an expert"></td>
<td>

The phone page at `/?build`, in five languages. The resident types nothing.

1. **Where.** The phone's place, or a typed address. The globe flies down to the street and the resident taps their building on the 3D map; its outline, floors and neighbours come from OpenStreetMap through our own MCP server.
2. **The questions.** About twelve, each one a picture: how old, who built it, how many homes, what happened to it, what carries it, the danger signs, other cracks, the crack's floor, inside or outside, the wall. Every answer is drawn into the building in 3D.
3. **Two photos.** The crack close up with a bank card as the scale, then the whole column, beam or wall from about 5 m. Brackets in the camera turn blue when the card fits.
4. **The answer.** In about a minute: the level in plain words, the width in mm, the risk for daily use and for the next earthquake, and the one thing to do now. Category 3 and "Not sure yet" go to an expert.

**It can also:** read every question aloud · let the resident change any answer, or say "I don't know" · ask for a retake, with pictures of a good photo · measure without a card, in pixels, and say so · warn at once when steel bars are exposed · ask after the photo what the crack does (does it grow, does it sound hollow when knocked) · show the case's progress (sent, an expert looks, answer) · save the answer as a picture or PDF · share the photo with the experts' wall and the place only when the resident ticks it.

</td>
</tr>
</table>

## The expert's interface

![The expert's wall: the globe with every case in its level's colour; the cases sorted by risk, the list with the score behind each level, the cards; a case opened: the crack in mm, the photo alone, the movement of the crack, the risk matrix and the building the resident drew](docs/images/video_expert_v3.webp)

The wall at `/?wall`, on the expert's own computer only. It opens on a globe: the real Earth in black and white, every shared case glowing in its level's colour, the most urgent first. A click flies down to the building in 3D among its neighbours; a second click opens the case:

- **The crack** in mm at every point: a loupe at the widest point, every crack in its own colour, the width along each crack with its error.
- **How it moved:** opening and sliding, read from the crack's two faces.
- **The risk matrix:** element, mechanism, severity and context, the score and the level, each point a click to change.
- **The element:** photo 2 with its parts named by SAM 3.1.
- **The heat maps:** where the model sees the crack and how sure it is.
- **The building:** as the resident drew it, in 3D, in plan and in section, with what is still not known.

**It can also:** sort the cases by risk, as a list with the score behind each level or as cards · filter by level and priority (exposed steel, a case waiting more than 7 days) · count the open cases, those that need an expert and those over the limit · switch the globe to a flat map · play the resident's knock on the wall · remove a false crack, draw a missed crack or spalling, and save it so the model learns · change any point of the matrix and see the level change · confirm a case, which moves it to Confirmed.

### The expert corrects a case

![The expert corrects a case the app was not sure of: removes the pipe the model took for a crack, draws the piece of crack it missed, saves it so the model learns, sets the risk matrix, writes a short review and confirms Category 1; the case moves to Confirmed](docs/images/video_expert_corrects_v3.webp)

The expert has the last word. Here the app was not sure: the expert removes a pipe the model took for a crack, draws the piece it missed and presses **Save & learn**: the correction retrains the crack model behind a check (D133). Then the level: the expert sets the matrix, writes why and confirms. Every Category 3 and every "Not sure yet" waits for this step.

### How the crack moved

![The expert's crack view, zoomed in: blue double arrows across the crack show how far its two faces moved apart, yellow arrows how far they slid; at the top the opening 0.85 mm, the sliding 0.25 mm and "mostly opening"; below, the width along each crack with the widest and the narrowest point](docs/images/crack_movement_v2.jpg)

A crack's two faces were once one surface: the bumps of one match the hollows of the other. Matching them gives how far the crack **opened** (blue) and how far it **slid** along itself (yellow), at every point. The bar below reads the width along each crack, with its error. A crack measured twice with a bank card that has grown by more than the two photos' errors raises the level by one step (E. Corres Sojo's rule: only growth beyond the error counts); the movement itself is shown only and never lowers a level.

### Three models, one case each line

Ten cases from the team's field visit in Barcelona, two per line. Each model does one job, and none of them decides the level:

- **U-Net** (our crack model v5) finds every crack on photo 1, the close-up with the card; each crack in its own colour.
- **SAM 3.1** names the parts on photo 2, the whole element: column, wall, beam, slab, window.
- **ConvNeXt** says which element photo 2 shows, and whether there is spalling (illustrative threshold, D61).

![Ten field cases, each as three pictures side by side: U-Net's cracks on the close-up in colours; SAM 3.1's parts on the whole element (columns red, walls green, beams yellow, slabs blue); ConvNeXt's element and spalling with their percentages](docs/images/three_models_field.jpg)

These are the models' raw results, mistakes included: U-Net also traces a fence and the edges of broken plaster, which is why the expert can remove a false crack and draw a missed one. Cards blurred; photos used with the team members' consent.

### On real elements

The second photo shows the whole element. The app carries the crack across, traces every crack inside the element's outline, and SAM 3.1 names the parts. Here on a building cracked by an earthquake, from the EPFL test photos [Pantoja-Rosero et al. 2022](https://doi.org/10.1016/j.conbuildmat.2022.128264) (CC BY 4.0):

![Three pictures of the same cracked wall after an earthquake: the close-up with its cracks traced; the whole facade with the wall in light blue and the cracks in red; the facade read by SAM 3.1, the walls in green, windows and balconies in their own colours, the same cracks in red](docs/images/example_wall_epfl.jpg)

<sub>Of five such photos, two are used in the app's test cases (D113).</sub>

With a bank card, the crack is measured in millimetres, with how it moved (`src/measure/kinematics.py`).


## How it works

```mermaid
flowchart LR
    Z["Resident<br/>where the building is,<br/>drawn tap by tap"] --> A
    A["Photo of the crack,<br/>bank card beside it,<br/>and the whole element"] --> B["Photo check<br/>close-up? sharp?<br/>else Retake"]
    B --> C["Vision<br/>crack model finds the crack,<br/>SAM 3.1 extends it,<br/>autoencoder heatmap"]
    C --> D["Measurement<br/>width in mm at every point,<br/>length, angle, shape"]
    D --> E["Written rules<br/>risk matrix:<br/>element × pattern × width,<br/>place in the building,<br/>raises only"]
    E --> F["Answer<br/>Retake · Not sure yet ·<br/>Category 1 · 2 · 3,<br/>with its reason"]
    F --> G["Expert<br/>finds it on the globe,<br/>flies to the building in 3D,<br/>by priority, confirms every<br/>Category 3 and referral"]
    G -. "corrections retrain the models" .-> C
    classDef person fill:#ffffff,stroke:#111111,color:#111111
    classDef rule fill:#d9d9d9,stroke:#555555,color:#111111
    classDef model fill:#111111,stroke:#111111,color:#ffffff
    class Z,A,G person
    class B,D,E,F rule
    class C model
```

<sub>White: people. Grey: written rules and plain measurement. Black: learned models.</sub>

- **The building first.** The resident taps drawings: the outline and the neighbours come from OpenStreetMap through our MCP server; the rest is what the resident sees. It is context for the expert and never lowers a level.
- **Two photos.** Photo 1 is the crack close up with a bank card (85.60 × 53.98 mm) as the scale; photo 2 is the whole element. The card links them, so the app knows where the crack sits on the element.
- **Models only see.** The crack model finds the crack and decides whether there is one; SAM 3.1 extends it along faint branches; other models say whether the photo is a close-up and which element it shows. Any model that is unsure sends the case to "Not sure yet".
- **Rules decide.** Since D219 the category is the score of our crack assessment matrix v1.1: Score = E + M + S + C (element, mechanism, severity, change and context; the context is weighed, not added, D301), 0 to 3 Category 1, 4 to 5 Category 2, 6 or more Category 3, with overrides and red flags; an answer the resident does not know is scored at both ends, and if the category differs an expert decides (`src/triage/score.py`, `spec/features/score_matrix.md`). On a checking set of 96 real cases with the team's fair levels the app now gives the same level in 45 (31 before), none lower and no Category 3 missed; the rest are mostly Not sure yet (D222 to D225, `spec/features/fair_levels.md`). Before it, the risk matrix v3 crossed the crack pattern with the width; the element, the place on it, the place in the building (low floors or the outside wall, D190), a joint the resident tapped (D191) and warning signs can only raise the level. We look only at reinforced-concrete homes in informal areas; hospitals and factories carry other loads. After the call with the expert Enrique Corres Sojo the element comes first: a crack in a column, beam, slab or load-bearing wall is at least Category 2, one in a partition or infill wall a step lower; shear and joint cracks count as brittle (Category 3 on a carrying element); masonry walls are read with looser widths than concrete; a school, clinic, many people or a tall building raise the level one step. Beside the level the app gives two risks, for daily use now and for the next earthquake, and each crack type is drawn with how it fails (D164 to D168, `spec/features/enrique_rules.md`). The priority inside a level is written rules too. Every value is illustrative until our expert partners calibrate it (`src/triage/risk_matrix_v3.json`, `src/triage/priority.py`).
- **Five answers only.** Retake, Not sure yet, Category 1 (monitor), Category 2 (low-cost advice and a recheck), Category 3 (an expert must confirm). There is no "safe".

## Where AI is used

Learned models only see. Every level comes from written rules in `src/triage/`, so the same photos always give the same answer and every answer names its rule. Each model is measured against the plain way of doing its job, and the table says where it loses.

| Job | Done by | Compared with | Result so far |
|---|---|---|---|
| Find the crack | U-Net, ResNet-34 encoder (crack model v5, trained also on the EPFL photos of cracked buildings after earthquakes), two thresholds | Our previous model v4 | Our 76 real cases: 3 cracks missed (v4: 9). Building concrete, 588 unseen tiles: 20 of 281 missed, 8 false alarms on 307 clean tiles (v4: 19 and 5) |
| Trace the whole crack | SAM 3.1 adds the lines connected to the crack found | The crack model alone | Same 588 tiles: 84.4 % of the crack traced instead of 81.6 %, the same 19 missed and 5 false alarms. Alone, SAM would have drawn cracks on 35 of the 307 clean tiles, so it never decides |
| Is the photo a close-up? | ConvNeXt-tiny on PHI-Net's scene classes | No check | No whole building let through without a crack; a far photo with no crack line is a retake, never "No crack found". Our 76 real cases: 1 sent to retake (before: 20) |
| Which element is it? | ConvNeXt-tiny on PHI-Net | Our first element model | Answers 67 % of 579 test photos with confidence, right on 86 % of those; a column called something else 4.9 % of the time (first model: 20.5 %) |
| What looks different from sound concrete | Autoencoder trained on 39,885 sound-concrete photos | No check | Lights up the crack on 256 of 281 tiles, a false area on 0 of 307 clean tiles. It does not see soft stains (rust, damp): shown only, never a level |
| Exposed steel on the close-up | SAM 3.1 asked for bars | Our real close-ups, checked by eye | About 15 bars found, none falsely, about 8 missed (under rubble or in shadow). When seen, the crack widths are not used and an expert looks |
| Spalling as an area | SAM 3.1 with four prompts | Photos with and without spalling | Not reliable: the best prompt lit 52 % of spalling photos and 22 % of clean ones. Not shown |
| Width in mm | Plain measurement from the bank card, no AI | A printed gauge with known widths | Gauge and script ready; no photos taken yet |
| How the crack moved | Plain measurement: the two faces matched, no AI (method of [Pantoja-Rosero et al. 2022](https://doi.org/10.1016/j.conbuildmat.2022.128054)) | The known movements of the authors' 56 published test cracks | Sliding within 0.85 px; opening 1.4 px too large (their masks include border pixels); "mostly opening" or not right on 50 of 53. Shown only |
| The level | Written risk matrix, no AI | An expert's visual check | Not run yet: it needs expert-labelled photos of our own |
| Priority inside a level | Written rules, no AI | The order an expert would choose | Not run yet; every value illustrative until calibrated |
| Hollow or solid from a knock | A written rule on the knock's pitch and ringing, no AI | An expert's knock test | Not run yet: 0 knocks labelled by experts; shown only |
| The building's outline and neighbours | OpenStreetMap through our MCP server, no AI | What the resident taps | The outline as mapped; floors only where mapped. Untrusted input: it never lowers a level |

These are scores on public photos, not on our own. Success means beating an expert's visual check on held-out, expert-labelled photos while missing almost no Category 3 cases; we stop or redesign if the tool misses Category 3 cases that experts would flag. Details: `docs/experiments/`.

## Where we are (16 Dec 2026)

- **Working:** the resident's app from the globe to the answer, in five languages; the photo check, the crack model with SAM 3.1 tracing, the bank-card measurement in mm, every crack in its own colour, how each crack moved; the element and scene models; the risk matrix with the two risks and the red flags; the expert's wall with its globe, its corrections that retrain the crack model, and Confirmed cases.
- **New this week:** the expert's notes after our meeting: other walls and columns asked first, more than five floors raises the context, a tall building touching the next, a low earthquake hazard is no guarantee (D294 to D297); the context weighed, not added, and the crack's floor counts (D300, D301); every simulated case has a place on the globe (D299); the same photo read twice stays one case with one number (D302).
- **Not yet:** spalling, rust and damp as areas; a material model; every threshold and every priority is still to be calibrated with expert-rated cases.
- **Next:** real cases from residents, expert-labelled photos for the comparison with an expert's visual check, the app online.
- The full history: `docs/status_history.md` and `spec/decisions.md`. This week: `docs/weekly_todo.md`.

## Run it

Tests:

    pip install -r requirements.txt
    pytest

The app:

1. Python 3.10 or newer. With an NVIDIA GPU, install torch first with the CUDA build named in `requirements.txt`; without one the app runs on the CPU, slower (a few seconds per photo).
2. `pip install -r requirements.txt`
3. Download the model file [unet_crack.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/model-v5/unet_crack.pt) (v5, about 98 MB, release `model-v5`; v4 stays in release `model-v4`) and put it in `models/`. Also download [element_convnext_tiny_phinet6_v2.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/models-element-scene-v1/element_convnext_tiny_phinet6_v2.pt) and [scene_convnext_tiny_phinet1.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/models-element-scene-v1/scene_convnext_tiny_phinet1.pt) (release `models-element-scene-v1`, about 106 MB each, PHI-Net licence: non-commercial) into `models/`; without them the app runs without the element and scene checks (`models/README.md`).
4. On this laptop only: `py -m streamlit run src/app/second_look.py`, then open `http://localhost:8501/?build` (the user app: the building, then the photo), `http://localhost:8501` (the photo only) and `http://localhost:8501/?wall` (the expert's wall). The wall with `&set=real` shows only real cases (residents' own photos and the team's), with `&set=demo` only the team's six demo cases (population C, `src/app/simulate_c.py`).
5. With a public link for phones (class demo): `py src/app/launch.py`. It opens the team's fixed link https://cranium-bladder-tapioca.ngrok-free.dev through ngrok (install it, then `ngrok config add-authtoken <your token>` once; never commit the token), so the QR is always the same (`docs/presentation/midterm/assets/qr_fixed.png`). Only one laptop can serve that link at a time. Without ngrok it falls back to a random Cloudflare link (`winget install --id Cloudflare.cloudflared`). It prints the phone link, the wall link for a teammate and the QR page (`http://localhost:8501/?qr`). The link only answers while the app runs; the free ngrok plan shows a one-time "You are about to visit" page first.
6. To measure a crack: lay a bank card (or any card that size) flat on the wall next to the crack, all four corners visible, number covered; hold the phone parallel to the wall. The phone page then shows the width, length and camera tilt; each photo on the live wall opens its own page with the numbers. After a code update, stop the launcher (Ctrl+C) and start it again: a running app keeps the old code in memory.

Photos are analysed in memory and never saved; the wall forgets them when the app stops.

## Repository

| Folder | What is in it |
|---|---|
| [`src/quality/`](src/quality/) | the photo check and the scene check |
| [`src/segmentation/`](src/segmentation/) | the crack model (prepare, train, predict, decide, evaluate) and SAM 3.1's extension; `learn.py` retrains the crack model on the expert's corrections, behind a check (D133) |
| [`src/measure/`](src/measure/) | bank-card detection, camera tilt, every crack's width and length in mm |
| [`src/anomaly/`](src/anomaly/) | the autoencoder trained on sound concrete, its heatmap and the area rules |
| [`src/element/`](src/element/) | the element and spalling models, SAM 3.1's parts, what photo 2 adds |
| [`src/triage/`](src/triage/) | the risk matrix, the pattern rules, the priority inside a level (`priority.py`), the dispatch rule and the evaluation tables |
| [`src/app/`](src/app/) | the app: the building drawn tap by tap (`builder.py`, `builder.js`, `builder_art.js`) in one 3D scene beside the questions (`builder_stage.js`, D229), the answers' pictures in 3D (`builder_pics.js`, D233), the crack's two photos in the page (`builder_cam.js`, D235), five languages (`builder_lang.js`, `i18n.json`, D232) and the same building for the expert (`building_view.py`, `builder_case.js`), phone page, live wall, crack viewer (layers, angles per segment, corrections), questions and knock, the photo in steps, theme, launcher, simulated residents (`simulate.py` all of them, each at a demo place, D299; a photo read again keeps its one number on the wall, D302, `simulate_b.py` the thirty-eight cases for the expert, D129, D140, `simulate_c.py` our own card photos at demo places, D152), and the wall's globe (`world_map.py`, D196 to D201) |
| [`src/mcp_osm/`](src/mcp_osm/) | the MCP server for building data from OpenStreetMap: one building, the outlines around a place, a typed address |
| [`tests/`](tests/) | the tests: run `pytest` |
| [`spec/`](spec/) | the constitution (mission, roadmap, tech stack), one spec per feature, the decisions log |
| [`docs/`](docs/) | data map, sources, experiments, literature notes, weekly to-do, the images of this README |
| `models/`, `data/` | model files and local data, never committed (the models are on GitHub Releases) |

`AGENTS.md` is the system constitution: how anyone, a person or a coding agent, works in this repository.

## Data

The concept is cracks in buildings in slum-like, informal neighbourhoods. See `docs/data_map.md`: every source is ranked by how close it is to that case.
- Closest public data: expert surveys of damaged buildings after the Haiti 2010 and Nepal 2015 earthquakes, rated light / moderate / severe (one rating per building, no scale).
- Building and masonry crack images: METU, Darbhanga, Strathclyde (crack / no crack, no scale).
- Generic crack pixels for pre-training: CrackSeg9k, crack-seg. Bridge and pavement sets are off-concept.
- From the EPFL group of E. Corres Sojo, our reference crack expert: photos of plastered and masonry buildings cracked by earthquakes, with crack masks (TOPO-Loss, CC BY 4.0), lab walls with crack masks (DIC, CC BY 4.0), and test cracks with known movements (crack kinematics, CC BY 4.0). Crack model v5 learned from the first two.
- Our own: the team's field photos with a bank card, with the team members' consent; in the top video the card is shown with the IAAC card's face at its real size and place. On the wall, six of them are shown at real places chosen by the team (population C, D152); the places and the building's answers are a demo, not data.
- The globe and the maps: NASA's Blue Marble (public domain), CARTO's dark map and OpenFreeMap's buildings, both from OpenStreetMap ([143] to [145] in `docs/sources.md`).
- Still to collect: our own phone photos with a bank card next to the crack, rated by a structural expert.

**Can we train with it?** Partly. There is enough public data to train the step that finds cracks (segmentation and detection). There is not enough to train or prove the step that rates danger: no public dataset has our seven crack patterns, a scale for width in mm, or an expert's rating per crack. Those come only from our own photos and the expert partners (`docs/data_map.md`, section 0b).

Raw data is not committed; `data/` stays empty in the repository.

## AI usage

| | |
|---|---|
| Tools | Claude Code (agent) |
| Why | to move fast on models, measurement and an app that were new to us, and for first drafts of the specs and texts |
| Where | the training and evaluation scripts, the measurement code, the risk matrix and priority code from our written rules, the app, the building drawings and the crack viewer, the autoencoder, SAM 3.1's extension, the globe on the wall, the figures and the images and video of this README, and first drafts of the specs and the decisions log |
| How | every feature starts as a spec in `spec/`, then code, then tests (about 2,900); every model is scored on photos it never saw and against the plain way; thresholds are chosen on validation photos and reported on test photos; the levels come only from written rules; the team reads every decision in `spec/decisions.md` |

Lessons learned:
- **A number that looks good can hide a blind model.** The autoencoder's first threshold flagged almost nothing on real plaster; it was set on rough concrete. Look at the pictures, not only the score.
- **A strong model is not a judge.** SAM 3.1 traces cracks beautifully but draws them on clean walls too, so it may only extend a crack our own model found.
- **Never mix pictures that do not belong together.** A drawn close-up next to a real, unrelated element photo looks convincing and proves nothing; every case now shows one crack in both photos, or stays alone.

## Licence

Code under the MIT License (see `LICENSE`). Datasets follow their own terms (`docs/sources.md`).
