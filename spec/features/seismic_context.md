# Feature: the earthquake at the place, from location and date (`src/mcp_osm/seismic.py`, D215)

Status: specified and coded on 8 Dec 2026. Part B of Enrique's questions (call of 30 Nov 2026): magnitude and distance of the earthquake, the earthquake zone and aftershocks. Nothing here is asked of the resident: it comes from the place they shared and the date of the photo.

## Inputs
- The place: `result.place` (lat, lon), only when the resident shared it (rule 9). No place: nothing is looked up, and every answer is "not known".
- The date: when the photo was taken (`taken_at`, from the photo's own record), else when it arrived (`received_at`), else today.

## What comes back (`context(lat, lon, date)`)
1. **Hazard (the earthquake zone).** The GEM Global Seismic Hazard Map v2023.1 [148]: peak ground acceleration on rock with a 10% chance of being exceeded in 50 years (475-year return period), in g, read at the place from the 0.05° grid. Put in words with bands (illustrative until calibrated; assumption: close to the legend of the older GSHAP map, to check):
   | PGA | Words |
   |---|---|
   | under 0.08 g | low |
   | 0.08 to 0.24 g | moderate |
   | 0.24 to 0.40 g | high |
   | 0.40 g and over | very high |
   The grid lives in `data/raw/gem_gshm/` (not in git; CC BY-NC-SA 4.0, research use only). No grid, sea or a point the map does not cover: "not known". GEM itself warns that places shown as low hazard can still have damaging earthquakes: a low hazard never lowers anything.
2. **The earthquake (the event).** From the USGS earthquake catalogue [149]: earthquakes of magnitude 4.5 or more within 300 km in the 730 days before the date. Each gets its distance (great circle, epicentre to place), depth and the days before the photo. **Strong near the place** (illustrative until calibrated): magnitude 5.0 to 5.9 within 30 km, 6.0 to 6.9 within 80 km, 7.0 or more within 200 km. The event shown is the largest of the strong ones (then the nearest); if none is strong, the largest one is shown as "recorded, not strong here".
3. **Aftershocks.** Earthquakes of magnitude 4.0 or more within 100 km from 30 days before the date until 30 days after it (or now): how many before the photo, how many after it, the largest and the latest. "Active" when there was at least one in that window.
4. **History.** Earthquakes of magnitude 5.0 or more within 100 km since 1900: how many and the largest. The catalogue misses smaller and older ones (assumption: it is fairly complete only for recent decades), so the count is a lower bound.

Every part says where it came from, when it was asked, and `trust: "context_only"`. A failing source gives `found: false` for that part only.

## What it may change (rule 8: context only, never lowers)
In the two risks (`src/triage/two_risks.py`, D165), only the risk in the next earthquake, and only upwards:
- **+1** when the hazard is high or very high;
- a strong earthquake near the place before the photo counts as the building sign "an earthquake already hit it" (the same sign as the resident's answer, counted once with the other building signs).
- Aftershocks and history are shown to the expert; they raise nothing.

The level (Retake, Expert needed, Category 1 to 3) never changes: it stays with the risk matrix (rule 5). Low hazard, no event and "not known" change nothing.

## Who sees it
- The expert: the case's Building tab, one block "The earthquake at this place" (hazard, the event, aftershocks, history, with sources). The earthquake code of the country stays a link (IAEE World List [123]): the app holds no table of codes.
- The resident: nothing new on the phone.
- The MCP server offers it as two tools, `seismic_hazard_at(lat, lon)` and `earthquakes_near(lat, lon, date)`.

## Good-citizen rules for USGS
Three requests per lookup, a 20 s timeout each, a client name without personal data, an answer cache of one hour per place (rounded to 0.01°) and date. Only numbers leave the module: the catalogue's place names and titles are never passed on.

## Tests (`tests/test_seismic.py`, no network)
- The grid read: a small synthetic GeoTIFF in the same layout gives the right value, sea gives "not known".
- Bands at their edges.
- The strong-near rule at its edges; the choice of event; distances.
- Aftershocks before and after the photo.
- A failing source gives "not known" and nothing raised.
- Two risks: high hazard raises the earthquake risk once; a strong event counts as the building sign once; low hazard and "not known" change nothing; the risk now never changes.
