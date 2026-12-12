<p align="center"><img src="docs/images/logo_wordmark.png" width="440" alt="Second Look: the word mark, with the two O's of Look drawn as scan frames, one white and one cyan"></p>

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

Residents of old concrete buildings see cracks every day but cannot tell a harmless one from a warning sign, and engineers are too few to look at them all. Second Look sorts them. A resident first shows where the building is: the globe flies down to it, and the building stays on the screen in 3D while the questions come beside it, one under the other; each answer is drawn into the building with its number (D229). The real outline comes from the map, then what is around it, its floors and the floor of the crack. Then they photograph the crack with a bank card beside it, and the whole beam, column or wall. The app traces every crack, measures its width in millimetres at every point and reads its pattern; written rules give one of five answers with its reason. An engineer finds each case on a globe, flies down to its building in 3D, sees it with its priority, and confirms every serious one.

<p align="center"><b>The model measures, rules decide, an engineer confirms.</b></p>

![The engineer's wall in 15 seconds, in light mode: the real Earth in black and white, the cases glowing on it; a click on the point in Kenya flies down to the place in 3D among the real buildings, and Kenya under the map turns bold in red, the case's level; a second click on the same point opens the crack card: the crack measured in mm on the left with the bank card blurred; on the right the building the resident drew, its 3D model, its floor plan and its picture cards, then the SAM 3.1 map of the whole element, the wall in green; closing flies back up to the globe, and the 2D switch flattens the world](docs/images/app_tour_15s.webp)

<sub>The engineer's wall on 7 December 2026, on the team's own photos with a bank card beside the crack (the cards blurred). The six places are a demo chosen by the team on six continents to prepare for real cases, marked DEMO in the app: the places, the building's answers and the knock sounds are the team's; the widths and the levels are the app's own reading of the photos. For this video the Kenya case was put in a public park in Nairobi, so the 3D marks no one's home (D203). No resident's photo appears in this repository.</sub>

## The problem

Residents of old buildings see cracks every day but cannot tell a harmless one from a sign of structural failure, and engineers are too few to inspect every building.
Tripoli, February 2026: two blocks collapsed on 8 February (14 to 15 dead, per AFP and Reuters), and 114 buildings were ordered evacuated.
Rana Plaza, Dhaka, 2013: cracks were visible the day before the collapse.

## The app

### The building and its surroundings, tap by tap

Before the photo, the resident shows the building, typing nothing. The phone's place (or a typed address) finds the real building outlines around it through our own MCP server on OpenStreetMap; the resident taps theirs. Then, on drawings: the street side, what is around and on which side (water, a hill, a steep edge, a big road, a train, digging, trees, a broken pipe, close homes, a factory, a holding wall, water after rain, filled ground), the sides that touch a neighbour and how high it is, the land and the ground; what the building is, its parts and its age, its floors above and underground, what is on each floor, a floor higher than the others, floors built later, the bottom, how it goes up, the roof, what carries it, what it has, what happened to it and how it is now; and on the floor of the crack: the room, the posts the resident sees and the crack's place. A transparent 3D model that turns and the plan of the floor build up with each tap. The element and the crack are never asked: the photos show them. Every screen has "I don't know"; nothing here moves a level (`spec/features/building_builder.md`).

After the call with the engineer Enrique Corres Sojo (D158), more is asked the same way: which drawing looks most like the building, who built it, the front and the side in steps, how many people sleep or work there, what is around the stairs or lift, how strong the earthquake was (what was felt), what the cracked part is made of and whether other walls are cracked. On the wall, every answer left open is listed with its worse reading, and the engineer answers his questions in his order (does the crack fit the element, which element, does it carry the building, which damage mode) and then rates two risks apart: for the normal use now and for the next earthquake. Red flags (leaning, collapse, bent bars, an X crack in a column, stairs torn away, ground movement, loose parts, gas or wires) are one question with pictures: any one is Category 3 at once, with what to do now (D216). From the shared place and the photo's date the app reads the earthquake hazard (GEM 2023), the last strong earthquake, its aftershocks and the history since 1900 (USGS), for the engineer; it can only raise the risk in the next earthquake (D215). The readings are saved on the laptop and download as one table (`spec/features/engineer_reading.md`, sources in `docs/literature/enrique_followup.md`). The wall has two views, "To review" and "Confirmed": the engineer confirms each case, or corrects its level with one sentence why, and it moves to his own "Confirmed" view under his level, beside the app's (D227). Confirming also saves his crack edits and retrains the crack model, and his answer to "Which element is it?" is kept as a label for the element model (D228, `spec/features/engineer_confirm.md`).

The short path after our reviews of 3 December (D172, D174): the place opens on an aerial photo with the map's outlines, the building already chosen to confirm; the floors come from the map (its parts and roof floors too) and are drawn as an architect's elevation; the resident types how many homes and how many stairs, and the app estimates the people from the country's average household size (UN DESA 2022); what carries the building is chosen from real photos; what happened and how it is now are elevations of the building; then "Where is the crack?", where a missing floor can be added. The rest stays under "Tell us more" (`spec/features/building_builder.md`).

The finish (D159 to D161): the phone page opens with two ways in (the building first, or just the photo), shows the resident's own photo and the app's steps while it works, the three steps on top of the result, pictures of a good photo on Retake, and the crack in magenta on every photo, so red means Category 3 only. The user app has a short path and "Tell us more". On the wall, pictures rise and fade in as you scroll, the case opens in tabs (Building, Crack, Your reading, 3D), and rated cases carry a mark (`spec/features/clean_finish.md`).

The path today, step by step (7 Dec 2026): the address or the phone's place, then "Seen from above: is this your building?" on the aerial photo; more cracks; the street side and what is around, already marked from the map for the resident to check; the sides that touch; the land; the age and who built it; the floors from the map; what carries it, chosen from real photos; what happened and how it is now; the floor of the crack, tapped on the elevation; the room; where exactly the crack is, chosen on the engineer's drawings of a frame; where it is on the plan; and then the photo. A 3D model that turns and the plan from above build up at the top with each tap.

![The user app in five steps: seen from above, is this your building, on the aerial photo; the street side, already marked from the map; what carries it, chosen from real photos; where is the crack, tap its floor on the elevation; where exactly is the crack, on drawings of a frame](docs/images/app_user_steps.jpg)

### The photo

A resident opens the phone page, ticks what applies (a bank card next to the crack, share with the engineers' wall, share the place), presses Confirm and sends the photo. First the measuring moment plays over the photo: a scan line, the card's corners locking on, the crack traced and the width counting up (D157). The answer comes back as one card in plain words, in the level's colour and with its sign: a headline such as "Check it again in a month", the width rounded ("about 0.5 mm wide"), the rule's reason under "Why" and the one thing to do now; the exact numbers fold away under "Details for the engineer" (D155). Then come a few short questions, and the crack to explore: zoom, drag, click the widest or narrowest point for a loupe with the width there. Then the app asks for a photo of the whole element, finds the crack on it, and gives the level.

![The phone page in three parts: the start page with the three rules Close, Card, Wall only and the boxes to tick; the answer, Crack found and Category 2 with its reason, and what to do now; the photo of the whole element with the wall in light blue and the crack in red](docs/images/app_phone.jpg)

| The crack to explore | What the app told the resident, as the engineer sees it |
|---|---|
| ![The crack viewer on the team's field photo: the loupe at the widest point with the calliper and the width in millimetres; chips for widest, length, scale and number of cracks; the width along every crack with its grey error band](docs/images/app_crack_viewer.jpg) | ![The box What the app told the resident, in red: five pieces of simple advice, marked as general precautions and not an engineer's assessment](docs/images/app_told.jpg) |

What the viewer shows:

- **Every crack.** Independent cracks are told apart and coloured by width, by angle or by crack; a crack the model found in pieces with small gaps stays one crack. The widest point over all of them decides the level.
- **The width at every point.** In millimetres with the bank card, in pixels without it, never invented.
- **The crack's shape.** Its angle, how straight it runs, its branches and the closed cells of a network, which the written rules read to suggest its type.
- **What looks different from sound concrete.** The autoencoder's heatmap, as a separate layer.
- **How the crack moved, as a crack engineer reads it.** Blue arrows across the crack show its opening, amber arrows along it its sliding, read from the crack's two faces: they were one surface, so the bumps of one match the hollows of the other. This is the method of Pantoja-Rosero et al. (EPFL, 2022) used in E. Corres Sojo's PhD thesis on cracks in reinforced concrete (EPFL, 2024), written as our own code and checked on the authors' published test cracks.
- **How sure each width is.** A grey band of ± 1 pixel on the width chart: on a 50-year-old crack, photo widths matched a crack microscope within one pixel (Corres Sojo, ch. 5.2).

### How the crack moved

| Up close: opening and sliding | Read like an engineer |
|---|---|
| ![Up close on the field crack: blue double arrows across the crack show how far its two faces moved apart; chips at the top give the opening, the sliding and the reading](docs/images/crack_movement.jpg) | ![The Read like an engineer panel in the app's result window: how the crack moved, how sure the width is, and what this rests on](docs/images/engineer_panel.png) |

Each result has a panel, **Read like an engineer**: how the crack moved, how sure the width is, what a crack along a steel bar means for the bar's grip, whether it has grown since an earlier photo, and the sources it rests on. A crack measured twice with a bank card that has grown by more than the two photos' errors raises the level by one step (E. Corres Sojo's rule: only growth beyond the error counts); nothing in the panel ever lowers a level.

### On real elements

The second photo shows the whole element. The app carries the crack across, traces every crack inside the element's outline, and SAM 3.1 names the parts. Here on a building cracked by an earthquake, from the EPFL test photos [Pantoja-Rosero et al. 2022](https://doi.org/10.1016/j.conbuildmat.2022.128264) (CC BY 4.0):

![Three pictures of the same cracked wall after an earthquake: the close-up with its cracks traced; the whole facade with the wall in light blue and the cracks in red; the facade read by SAM 3.1, the walls in green, windows and balconies in their own colours, the same cracks in red](docs/images/example_wall_epfl.jpg)

<sub>Of five such photos, two are used in the app's test cases (D113).</sub>

With a bank card, the crack is measured in millimetres, with how it moved (`src/measure/kinematics.py`).

### The engineer's wall

The wall opens on a globe: the real Earth from NASA's Blue Marble, in black and white, lit from the top left, turning slowly; every shared case glows on it in its level's colour, and the four levels are counted above it, each with its sign (D196 to D201). A 2D switch flattens it into one world map. A click on a point flies down to the place in 3D, among the buildings around it from OpenStreetMap, the case's own building in cyan as tall as its floors, and its country under the map turns bold in the level's colour; a second click opens the case, and closing it flies back up to the globe. The map adds context only: it never changes a level.

| The globe | A click: down to the place in 3D |
|---|---|
| ![The engineer's wall: the Earth in black and white with six glowing cases, the levels counted above it with their signs, faint rings around the globe, a 2D and 3D switch, and the countries under it by continent](docs/images/app_wall_globe.jpg) | ![The same map after a click on Kenya: Nairobi in 3D, a park and the city's buildings around a cyan block with the case's red point; Kenya under the map in bold red](docs/images/app_wall_fly.jpg) |

```mermaid
flowchart LR
    A["Globe<br/>every case glows<br/>in its level's colour"] -- "click a point" --> B["3D<br/>down to the place,<br/>the buildings around,<br/>its country in colour"]
    B -- "click again" --> C["The case<br/>the crack in mm,<br/>the building, the heatmaps,<br/>the engineer's reading"]
    C -- "close" --> A
    A <-- "2D / 3D" --> D["Flat world map"]
    classDef map fill:#ffffff,stroke:#111111,color:#111111
    classDef case fill:#111111,stroke:#111111,color:#ffffff
    class A,B,D map
    class C case
```

Below the map: a strip with the open cases, those waiting for an engineer, those over their time limit, exposed steel and how many were measured in mm; then one tab per answer, each with its sign. Each case carries a line of numbers for the engineer: widest width ± error, median, length, angle to vertical, model confidence and camera angle. Inside each tab the cases are sorted by priority, from the most to the least urgent, and each counter is a filter: in Category 3, *Immediate attention* (exposed steel bars, a danger sign, a very wide crack on a column or beam, or a case waiting more than 7 days), *High priority* and *Standard priority*; in Expert needed, *Review first* (it may be Category 3) and *Standard review*; in Category 2, *Escalation watch* (it may move to Category 3) and *Routine follow-up*. The priority comes from written rules (`src/triage/priority.py`), illustrative until calibrated, and never changes the level.

![The wall below the map: the strip of counters, the four level tabs with their signs, and Category 3 open with its priority filters: Immediate attention, High priority, Standard priority](docs/images/app_wall_priority.jpg)

A case opens beside the crack, under the app's name: the crack to explore on the left, measured in mm; on the right the level and its reason, and tabs that stay pinned while the panel scrolls: Building, Crack, Heatmaps, Your reading (D195, D204). The Building tab shows five lines from city to crack, the 3D to turn, the crack's floor from above with north, a cut through the floors with what is on each, what is around, the signs told as pictures, and what is still not known, to ask. A knock on the wall can be heard, with a first guess, hollow or solid, by a written rule (illustrative until calibrated, shown only).

![A case opened on the wall: the field crack in mm on the left, the bank card blurred, with the widest and narrowest points and the width along every crack; on the right Category 3 with its reason and the Building tab: the building in 3D with the crack's floor, the floor plan, the floors and what is around](docs/images/app_case_building.jpg)

<sub>To prepare for real cases, the team's own photos measured in mm are shown at real places on six continents (Haiti, Brazil, Kenya, India, Italy, Fiji), with the building's answers filled by the team: everything not from the photos or the map is marked DEMO (D152).</sub>

Shared results appear on the live wall, one tab per answer, as rows (type, width, place on the element, how long the case waits) or as cards. An engineer can correct the crack with the pencil; the correction retrains the crack model behind a check (D133). Earlier views of the wall:

| As rows | As cards |
|---|---|
| ![The live wall, Expert needed tab, as rows: three real results with type, width, place on the element and the days until the 7-day limit](docs/images/app_wall.jpg) | ![The same tab as cards: each crack traced in red with its element photo in the corner](docs/images/app_wall_cards.jpg) |

| A result opened over the wall: the field crack, in mm | The EPFL wall, in pixels (no card) |
|---|---|
| ![The field crack opened over the wall: the crack viewer in mm on the left; on the right Category 2, the element (load-bearing wall), the position from photo 2, the type not clear, the reason, and what the app told the resident in red](docs/images/app_result.jpg) | ![The EPFL wall opened over the wall: the cracks coloured by width without a scale, two possible pipes marked; on the right Expert needed, element not clear, surface map cracking, and the reason](docs/images/app_result_epfl.jpg) |

<sub>Real photos only: the team's own field cracks and two buildings cracked by earthquakes from the EPFL test photos (CC BY 4.0). Three of the four answer "Expert needed", each for its reason: an element the model is not sure of, or a crack pattern the written rules do not recognise. The app does not guess.</sub>

## How it works

```mermaid
flowchart LR
    Z["Resident<br/>where the building is,<br/>drawn tap by tap"] --> A
    A["Photo of the crack,<br/>bank card beside it,<br/>and the whole element"] --> B["Photo check<br/>close-up? sharp?<br/>else Retake"]
    B --> C["Vision<br/>crack model finds the crack,<br/>SAM 3.1 extends it,<br/>autoencoder heatmap"]
    C --> D["Measurement<br/>width in mm at every point,<br/>length, angle, shape"]
    D --> E["Written rules<br/>risk matrix:<br/>element × pattern × width,<br/>place in the building,<br/>raises only"]
    E --> F["Answer<br/>Retake · Expert needed ·<br/>Category 1 · 2 · 3,<br/>with its reason"]
    F --> G["Engineer<br/>finds it on the globe,<br/>flies to the building in 3D,<br/>by priority, confirms every<br/>Category 3 and referral"]
    G -. "corrections retrain the models" .-> C
    classDef person fill:#ffffff,stroke:#111111,color:#111111
    classDef rule fill:#d9d9d9,stroke:#555555,color:#111111
    classDef model fill:#111111,stroke:#111111,color:#ffffff
    class Z,A,G person
    class B,D,E,F rule
    class C model
```

<sub>White: people. Grey: written rules and plain measurement. Black: learned models.</sub>

- **The building first.** The resident taps drawings: the outline and the neighbours come from OpenStreetMap through our MCP server; the rest is what the resident sees. It is context for the engineer and never lowers a level.
- **Two photos.** Photo 1 is the crack close up with a bank card (85.60 × 53.98 mm) as the scale; photo 2 is the whole element. The card links them, so the app knows where the crack sits on the element.
- **Models only see.** The crack model finds the crack and decides whether there is one; SAM 3.1 extends it along faint branches; other models say whether the photo is a close-up and which element it shows. Any model that is unsure sends the case to "Expert needed".
- **Rules decide.** Since D219 the category is the score of our crack assessment matrix v1.1: Score = E + M + S + C (element, mechanism, severity, change and context), 0 to 3 Category 1, 4 to 5 Category 2, 6 or more Category 3, with overrides and red flags; an answer the resident does not know is scored at both ends, and if the category differs an engineer decides (`src/triage/score.py`, `spec/features/score_matrix.md`). On a checking set of 96 real cases with the team's fair levels the app now gives the same level in 45 (31 before), none lower and no Category 3 missed; the rest are mostly Expert needed (D222 to D225, `spec/features/fair_levels.md`). Before it, the risk matrix v3 crossed the crack pattern with the width; the element, the place on it, the place in the building (low floors or the outside wall, D190), a joint the resident tapped (D191) and warning signs can only raise the level. We look only at reinforced-concrete homes in informal areas; hospitals and factories carry other loads. After the call with the engineer Enrique Corres Sojo the element comes first: a crack in a column, beam, slab or load-bearing wall is at least Category 2, one in a partition or infill wall a step lower; shear and joint cracks count as brittle (Category 3 on a carrying element); masonry walls are read with looser widths than concrete; a school, clinic, many people or a tall building raise the level one step. Beside the level the app gives two risks, for daily use now and for the next earthquake, and each crack type is drawn with how it fails (D164 to D168, `spec/features/enrique_rules.md`). The priority inside a level is written rules too. Every value is illustrative until our engineering partners calibrate it (`src/triage/risk_matrix_v3.json`, `src/triage/priority.py`).
- **Five answers only.** Retake, Expert needed, Category 1 (monitor), Category 2 (low-cost advice and a recheck), Category 3 (an engineer must confirm). There is no "safe".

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
| The level | Written risk matrix, no AI | An engineer's visual check | Not run yet: it needs engineer-labelled photos of our own |
| Priority inside a level | Written rules, no AI | The order an engineer would choose | Not run yet; every value illustrative until calibrated |
| Hollow or solid from a knock | A written rule on the knock's pitch and ringing, no AI | An engineer's knock test | Not run yet: 0 knocks labelled by engineers; shown only |
| The building's outline and neighbours | OpenStreetMap through our MCP server, no AI | What the resident taps | The outline as mapped; floors only where mapped. Untrusted input: it never lowers a level |

These are scores on public photos, not on our own. Success means beating an engineer's visual check on held-out, engineer-labelled photos while missing almost no Category 3 cases; we stop or redesign if the tool misses Category 3 cases that engineers would flag. Details: `docs/experiments/`.

## Where we are (10 Dec 2026)

- **Working:** photo check, crack model with SAM 3.1 tracing, bank-card measurement, every crack in its own colour, element and scene models, the two linked photos, the risk matrix with the element first and the two risks, the crack viewer with each crack's opening and sliding, the autoencoder heatmap, growth since an earlier photo, the building drawn tap by tap and read from the map, the live wall with its globe.
- **New on 10 Dec:** the phone shows the 3D scene full screen with the questions in it; the answers are small 3D scenes or credited photos, the red flags six pictures (D233, D234); the crack's two photos are taken in the page, with brackets that turn blue when the bank card fills them (D235); the way in: the name breaks along its crack, the crack grows in the wall and the globe comes out of its light (D236); in the risk matrix an element, mechanism or severity of 0 keeps a crack out of Category 3 (D237, D248); the matrix sheet is in [`docs/matrix/`](docs/matrix/) (D238).
- **New on 9 Dec:** one 3D scene from the globe to the photo: the globe stays after the flight and zooms in to the building, the buildings around stand on the aerial photo, the resident taps theirs, then every answer is drawn into it (Three.js on the map) with a numbered label, the questions run beside it and close into a list, and one line says what changed, after the team's FRAME FIT change film (D229).
- **New since 2 Dec:** from the meeting with our structural engineer, the questions cut and made specific, the building read from the map, Street View of the chosen building and one 3D model at the end (D155 to D189); the place in the building (low floors, the outside wall) and a joint tapped by the resident now raise the level (D190, D191); the wall's name stays at the top, a case opens under it with its tabs pinned (D192 to D195); the wall's map became a globe of the real Earth that flies down to the building in 3D, with a 2D switch (D196 to D201); light is the app's default look (D202).
- **Not yet:** spalling, rust and damp as areas; a material model; other languages; every threshold and every priority is still to be calibrated with our engineering partners.
- **Next:** real cases with the building drawn by residents, engineer-labelled photos for the baseline comparison, the app online.
- The full history: `docs/status_history.md` and `spec/decisions.md`. This week: `docs/weekly_todo.md`. The plan to the final presentation on 17 Dec: `spec/constitution/roadmap.md`.

## Run it

Tests:

    pip install -r requirements.txt
    pytest

The app:

1. Python 3.10 or newer. With an NVIDIA GPU, install torch first with the CUDA build named in `requirements.txt`; without one the app runs on the CPU, slower (a few seconds per photo).
2. `pip install -r requirements.txt`
3. Download the model file [unet_crack.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/model-v5/unet_crack.pt) (v5, about 98 MB, release `model-v5`; v4 stays in release `model-v4`) and put it in `models/`. Also download [element_convnext_tiny_phinet6_v2.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/models-element-scene-v1/element_convnext_tiny_phinet6_v2.pt) and [scene_convnext_tiny_phinet1.pt](https://github.com/iaac-maai/operable_futures_research_studio_2026_Team_Jerome_Luis/releases/download/models-element-scene-v1/scene_convnext_tiny_phinet1.pt) (release `models-element-scene-v1`, about 106 MB each, PHI-Net licence: non-commercial) into `models/`; without them the app runs without the element and scene checks (`models/README.md`).
4. On this laptop only: `py -m streamlit run src/app/second_look.py`, then open `http://localhost:8501/?build` (the user app: the building, then the photo), `http://localhost:8501` (the photo only) and `http://localhost:8501/?wall` (the engineer's wall). The wall with `&set=real` shows only real cases (residents' own photos and the team's), with `&set=demo` only the team's six demo cases (population C, `src/app/simulate_c.py`).
5. With a public link for phones (class demo): `py src/app/launch.py`. It opens the team's fixed link https://cranium-bladder-tapioca.ngrok-free.dev through ngrok (install it, then `ngrok config add-authtoken <your token>` once; never commit the token), so the QR is always the same (`docs/presentation/midterm/assets/qr_fixed.png`). Only one laptop can serve that link at a time. Without ngrok it falls back to a random Cloudflare link (`winget install --id Cloudflare.cloudflared`). It prints the phone link, the wall link for a teammate and the QR page (`http://localhost:8501/?qr`). The link only answers while the app runs; the free ngrok plan shows a one-time "You are about to visit" page first.
6. To measure a crack: lay a bank card (or any card that size) flat on the wall next to the crack, all four corners visible, number covered; hold the phone parallel to the wall. The phone page then shows the width, length and camera tilt; each photo on the live wall opens its own page with the numbers. After a code update, stop the launcher (Ctrl+C) and start it again: a running app keeps the old code in memory.

Photos are analysed in memory and never saved; the wall forgets them when the app stops.

## Repository

| Folder | What is in it |
|---|---|
| [`src/quality/`](src/quality/) | the photo check and the scene check |
| [`src/segmentation/`](src/segmentation/) | the crack model (prepare, train, predict, decide, evaluate) and SAM 3.1's extension; `learn.py` retrains the crack model on the engineer's corrections, behind a check (D133) |
| [`src/measure/`](src/measure/) | bank-card detection, camera tilt, every crack's width and length in mm |
| [`src/anomaly/`](src/anomaly/) | the autoencoder trained on sound concrete, its heatmap and the area rules |
| [`src/element/`](src/element/) | the element and spalling models, SAM 3.1's parts, what photo 2 adds |
| [`src/triage/`](src/triage/) | the risk matrix, the pattern rules, the priority inside a level (`priority.py`), the dispatch rule and the evaluation tables |
| [`src/app/`](src/app/) | the app: the building drawn tap by tap (`builder.py`, `builder.js`, `builder_art.js`) in one 3D scene beside the questions (`builder_stage.js`, D229), the answers' pictures in 3D (`builder_pics.js`, D233), the crack's two photos in the page (`builder_cam.js`, D235), five languages (`builder_lang.js`, `i18n.json`, D232) and the same building for the engineer (`building_view.py`, `builder_case.js`), phone page, live wall, crack viewer (layers, angles per segment, corrections), questions and knock, the photo in steps, theme, launcher, simulated residents (`simulate.py` all of them, `simulate_b.py` the thirty-eight cases for the engineer, D129, D140, `simulate_c.py` our own card photos at demo places, D152), and the wall's globe (`world_map.py`, D196 to D201) |
| [`src/mcp_osm/`](src/mcp_osm/) | the MCP server for building data from OpenStreetMap: one building, the outlines around a place, a typed address |
| [`tests/`](tests/) | the tests: run `pytest` |
| [`spec/`](spec/) | the constitution (mission, roadmap, tech stack), one spec per feature, the decisions log |
| [`docs/`](docs/) | data map, sources, experiments, literature notes, weekly to-do, the images of this README |
| `models/`, `data/` | model files and local data, never committed (the models are on GitHub Releases) |

`AGENTS.md` is the system constitution: how anyone, a person or a coding agent, works in this repository.

## Data

The concept is cracks in buildings in slum-like, informal neighbourhoods. See `docs/data_map.md`: every source is ranked by how close it is to that case.
- Closest public data: engineer surveys of damaged buildings after the Haiti 2010 and Nepal 2015 earthquakes, rated light / moderate / severe (one rating per building, no scale).
- Building and masonry crack images: METU, Darbhanga, Strathclyde (crack / no crack, no scale).
- Generic crack pixels for pre-training: CrackSeg9k, crack-seg. Bridge and pavement sets are off-concept.
- From the EPFL group of E. Corres Sojo, our reference crack engineer: photos of plastered and masonry buildings cracked by earthquakes, with crack masks (TOPO-Loss, CC BY 4.0), lab walls with crack masks (DIC, CC BY 4.0), and test cracks with known movements (crack kinematics, CC BY 4.0). Crack model v5 learned from the first two.
- Our own: the team's field photos with a bank card (in the README and its video with the cards blurred, with the team members' consent). On the wall, six of them are shown at real places chosen by the team (population C, D152); the places and the building's answers are a demo, not data.
- The globe and the maps: NASA's Blue Marble (public domain), CARTO's dark map and OpenFreeMap's buildings, both from OpenStreetMap ([143] to [145] in `docs/sources.md`).
- Still to collect: our own phone photos with a bank card next to the crack, rated by a structural engineer.

**Can we train with it?** Partly. There is enough public data to train the step that finds cracks (segmentation and detection). There is not enough to train or prove the step that rates danger: no public dataset has our seven crack patterns, a scale for width in mm, or an engineer's rating per crack. Those come only from our own photos and the engineering partners (`docs/data_map.md`, section 0b).

Raw data is not committed; `data/` stays empty in the repository.

## AI usage

| | |
|---|---|
| Tools | Claude Code (agent) |
| Why | to move fast on models, measurement and an app that were new to us, and for first drafts of the specs and texts |
| Where | the training and evaluation scripts, the measurement code, the risk matrix and priority code from our written rules, the app, the building drawings and the crack viewer, the autoencoder, SAM 3.1's extension, the globe on the wall, the figures and the images and video of this README, and first drafts of the specs and the decisions log |
| How | every feature starts as a spec in `spec/`, then code, then tests (2619 pass); every model is scored on photos it never saw and against the plain way; thresholds are chosen on validation photos and reported on test photos; the levels come only from written rules; the team reads every decision in `spec/decisions.md` |

Lessons learned:
- **A number that looks good can hide a blind model.** The autoencoder's first threshold flagged almost nothing on real plaster; it was set on rough concrete. Look at the pictures, not only the score.
- **A strong model is not a judge.** SAM 3.1 traces cracks beautifully but draws them on clean walls too, so it may only extend a crack our own model found.
- **Never mix pictures that do not belong together.** A drawn close-up next to a real, unrelated element photo looks convincing and proves nothing; every case now shows one crack in both photos, or stays alone.

## Licence

Code under the MIT License (see `LICENSE`). Datasets follow their own terms (`docs/sources.md`).
