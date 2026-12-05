<h1>TopoTrail</h1>

<p>
  <a href="https://github.com/LuanCortesM/Topotrail/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/LuanCortesM/Topotrail/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://plugins.qgis.org/plugins/TopoTrail/"><img alt="QGIS plugin repository" src="https://img.shields.io/badge/QGIS%20plugins-TopoTrail-589632"></a>
  <a href="https://doi.org/10.5281/zenodo.20295565"><img alt="DOI" src="https://zenodo.org/badge/DOI/10.5281/zenodo.20295565.svg"></a>
  <a href="LICENSE"><img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-blue"></a>
  <img alt="QGIS 3.22+" src="https://img.shields.io/badge/QGIS-3.22%2B-589632">
</p>

**A QGIS plugin for terrain-based field survey planning and topographic
coverage assessment, from a single DEM.**

Give TopoTrail a Digital Elevation Model and it derives slope, curvatures,
ruggedness, the topographic wetness index and the drainage network itself,
then produces in one run:

- **potential access zones** as polygons, with area;
- a **topographic coverage table** showing how well the zones cover the bands
  of elevation, north/south aspect and topographic wetness index of the area;
- a continuous **topographic suitability** raster and its complement, a
  **relative topographic risk** raster;
- a **transitability map** in five absolute, field-meaningful slope classes,
  with the legend written into the GeoTIFF;
- a **suggested route** between an origin and a destination — optionally
  through several intermediate destinations, in the order you give or in the
  exact optimal order — costed as **walking time** (Tobler's hiking function);
- an **access corridor** around that route;
- the **watercourse crossings** the route makes, one point each with the size
  of the stream and a field-check warning.

Walking time uses the on-path form of Tobler's hiking function. As implemented,
its typical error against time-stamped GPS traces from 31 regions was about 30%
on trails; off-trail times remain untested.

Version 1.x installs with nothing to `pip install`, runs on QGIS 3.22 through
QGIS 4, and works anywhere: the working CRS is chosen automatically, the
defaults were calibrated against real trails, and every constant is documented
with its evidence.

Portuguese documentation is kept in [`docs/pt_BR`](docs/pt_BR). The interface
and the Processing parameters are available in six languages — Portuguese,
English, Spanish, French, Chinese (Simplified) and Japanese — chosen from a
selector in the window; Portuguese and English are reviewed, the other four are
community drafts. Since 1.5.5 the run log written to the Processing panel
follows the chosen language too; the diagnostic `.log` file is a technical
record whose field names are in Portuguese.

---

## Contents

- [Who this is for](#who-this-is-for)
- [How it relates to existing tools](#how-it-relates-to-existing-tools)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Inputs and outputs](#inputs-and-outputs)
- [How the model works](#how-the-model-works)
- [Methodological limitations](#methodological-limitations)
- [Cartographic interpretation](#cartographic-interpretation)
- [Documentation](#documentation)
- [Support](#support)
- [Contributing](#contributing)
- [Citing TopoTrail](#citing-topotrail)
- [Credits](#credits)
- [Changelog](#changelog)

---

## Who this is for

Protected-area staff, field researchers and technical teams who need to plan how
to reach a point in mountainous terrain, or where a new trail could plausibly
run, **before** a field expedition — and who work in QGIS rather than in a
programming environment.

The concrete problem: in rugged terrain, deciding a route means weighing slope,
elevation and terrain form at once, over an area too large to inspect by eye.
Doing that in QGIS by hand means chaining raster calculator expressions,
reclassifications and cost-distance runs, and repeating the whole chain whenever
a threshold changes. Each run is hard to document and harder to reproduce, so
the reasoning behind a chosen route rarely survives into a report.

TopoTrail packages that chain into a single, parameterised, logged operation.
Every run writes a diagnostic log recording the plugin version, the versions of
its dependencies, every parameter and the distribution statistics of each
intermediate raster — so a route in a report can be traced back to the analysis
that produced it.

**What TopoTrail deliberately does not do:** it does not detect roads, pastures,
existing trails, land cover, watercourses, land tenure or legal restrictions.
Those are complementary layers to overlay in QGIS when the planning objective
requires a broader territorial analysis. A visually open area may not appear as
a potential zone if the relief at that pixel is penalised.

## How it relates to existing tools

Least-cost path analysis on raster surfaces is a mature field, and TopoTrail
does not attempt to replace the general-purpose implementations:

| Tool | What it does | Why TopoTrail exists alongside it |
|---|---|---|
| GRASS `r.walk` / `r.drain` | Anisotropic walking cost with Langmuir/Tobler-type functions, exposed in QGIS through the GRASS provider | More rigorous as a movement model, but it takes an already-built cost surface as input and offers no opinion on how topographic suitability should be derived from a DEM. TopoTrail's contribution is the *upstream* multicriteria step and its documentation. |
| GRASS `r.cost`, SAGA least-cost path | Isotropic accumulated cost from a supplied cost raster | Same: the cost surface is the user's problem. |
| QGIS Least-Cost Path plugins | Route between points on a cost raster | Route only; no suitability model, no zones, no corridor, no provenance log. |
| `leastcostpath` / `gdistance` (R) | Rich movement modelling, including anisotropy | Requires R and a scripting workflow; the target user here works inside QGIS. |

TopoTrail's default route search is **anisotropic**: with the walking-time cost
model the step cost comes from Tobler's hiking function, so climbing 100 m and
descending the same 100 m do not cost the same. Two isotropic models remain
available for comparison. Where a physiological hiking model matters more than
the suitability model, `r.walk` is the better tool, and TopoTrail's suitability
raster can be fed to it as a cost surface.

## Installation

### From the QGIS plugin repository (recommended)

1. In QGIS, open `Plugins > Manage and Install Plugins`.
2. Search for **TopoTrail**.
3. Install and enable it.

### From a ZIP

Download a release ZIP from the
[releases page](https://github.com/LuanCortesM/Topotrail/releases), then
`Plugins > Manage and Install Plugins > Install from ZIP`.

### Requirements

- QGIS **3.22** or later (QGIS 4 / Qt6 supported).
- Input rasters must have a defined CRS.

That is all. TopoTrail needs only what every QGIS installation ships —
**GDAL/OGR and NumPy** — so there is nothing to `pip install` on Windows,
Linux or macOS. SciPy is used when present; where it is missing (it is not a
dependency of the Debian/Ubuntu QGIS packages, for instance) an equivalent NumPy
implementation takes over and the results are the same. (`requirements.txt`
documents version floors for reference; it is not an install target.)

Verify from the QGIS Python Console, if you like:

```python
from osgeo import gdal; import numpy
print(gdal.__version__, numpy.__version__)
```

## Quick start

1. Prepare a **DEM** for your area of interest. Any CRS works — geographic DEMs
   are reprojected to the local UTM zone automatically; a projected CRS in
   metres is kept.
2. Open **TopoTrail** from the toolbar or the `TopoTrail` menu. The window is a
   four-step wizard: *Data → Products → Criteria → Run*.
3. **Data**: choose the DEM. Slope and curvatures are derived from it; only tick
   *own rasters* if you have a reason to supply them.
4. **Products**: the suitability and risk maps are always produced; tick the
   zones, the transitability map, watercourses and the route as you need. For a
   route, give an origin and a destination by file, by coordinates in the
   project CRS, or by clicking on the map — and, if you like, a point layer of
   intermediate destinations.
5. **Criteria**: the defaults are cautious starting points, not measurements
   (only two internal constants of the route cost were fitted to field tracks).
   Adjust them to your terrain, report the values you use, and check the
   altitude range for your area.
6. **Run**: choose an output file and format. The results are loaded into the
   project, styled.

The plugin is also available as a Processing algorithm (`topotrail:topotrail`),
so it can be scripted, placed in a model or batch, or run from the command line
with `qgis_process` once the plugin is installed:

```sh
qgis_process plugins enable TopoTrail
qgis_process run topotrail:topotrail -- INPUT_DEM=dem.tif \
    START_POINT_FILE=origin.geojson END_POINT_FILE=destination.geojson OUTPUT_FILE=out.gpkg
```

Every parameter not given takes its default; `qgis_process help topotrail:topotrail`
lists all of them.

**If you have no DEM to hand, start with [`exemplo/`](exemplo/README.md).** It
ships a small synthetic DEM, the origin, destination and an intermediate point,
a script that runs the whole chain in headless QGIS with all 52 parameters
written out, and the output values to compare against — route length, walking
time, accumulated ascent and number of watercourse crossings.

## Inputs and outputs

**Inputs**

- A Digital Elevation Model. **That is the only requirement.**
- Optionally, your own slope and curvature rasters, if you would rather control
  how they are derived (say so with the slope unit parameter; grids that differ
  from the DEM are aligned to it).
- Optionally, any raster as an extra weighted criterion — stoniness, vegetation
  cover, a cost surface.
- Optionally, a vector layer to keep away from — hydrography, roads, tenure
  boundaries, anything — excluded outright or made expensive.
- Optionally, an origin and a destination (point layers, coordinates in the
  project CRS, or picked from the map canvas), and a point layer of intermediate
  destinations.

**Outputs**

| Product | File | Notes |
|---|---|---|
| Continuous topographic suitability | `…_adequabilidade.tif` | 0–1 per cell |
| Relative topographic risk | `…_risco_topografico.tif` | 0–1 per cell |
| Transitability classes | `…_transitabilidade.tif` | 5 classes, legend and colours written into the file, in the active language |
| Potential access zones | `….gpkg` / `.shp` / `.kml` | polygons with `area_m2`, `area_ha` |
| Topographic coverage of the zones | `…_cobertura.xlsx` | one row per band of elevation, north/south aspect and topographic wetness index (TWI): share of the area, share of the zones, ratio, status (covered, below minimum, no zones, not assessed); a second sheet, "How to read", summarises each variable and explains the criteria. Relief only: it says nothing about sampling, access or habitat |
| Suggested route | `…_rota.gpkg` | `compr_m`, `tempo_h` (Tobler), `tempo_campo_h` (field pace), altitudes, number of legs |
| Access corridor | `…_corredor.gpkg` | buffer of the route, in metres |
| Watercourse crossings | `…_travessias.gpkg` | one point per event — a crossing, or a stretch where the route runs alongside a watercourse (`tipo`) — with basin area, class, length (`extensao_m`) and a warning |
| Alternatives corridor (optional) | `…_alternativas.gpkg` | every cell on some path at most *x*% costlier than the route; `area_ha`, `afastamento_max_m` |
| Slack over the optimal cost (optional) | `…_folga.tif` | per cell, how much costlier (%) the best path through it is |
| Diagnostic log | `…_diagnostico_topotrail.log` | one JSON record per step, for reproducibility |

## Working outside the area it was built for

TopoTrail was written for the Serra da Mantiqueira, and until 0.6.0 that
showed. Running it in QGIS against DEMs georeferenced in the Alps, Nepal, the
Andes, Lofoten, Alaska, the Netherlands, the Dead Sea, New Zealand and Colorado
turned up three things that broke silently, all of which are now handled:

**Slope unit.** `gdaldem slope` and the QGIS Slope algorithm return *degrees*;
TopoTrail works in *percent*. A degrees raster used to be accepted without
comment and produce a plausible wrong answer — on a test area the hard slope
constraint fell from 4.39% of pixels to 0.01%. The unit cannot be inferred from
the raster, because below 45 degrees and percent occupy the same numeric range,
so it is now declared and converted, and a raster exceeding 90 declared as
degrees is refused.

**DEM vertical unit.** A DEM in feet — still common in the United States — was
read as metres, so a Colorado scene at 8000–13500 ft was entirely discarded and
the run failed with a message that never mentioned elevation. Metres and feet
are now selectable.

**Elevation range.** The 0–2600 m defaults are Mantiqueira values. Elsewhere
they quietly delete the study area: 52% of an Alpine scene, 85% of an Andean
one, 87% of a Himalayan one. The plugin now reports how much it discarded, in
which direction, and the DEM's actual range.

Three things turned out to be portable already, and are worth knowing about:
the automatic UTM zone selection is correct worldwide; the alignment step
handles derived rasters at a different resolution, in a different CRS, or
clipped smaller than the DEM; and the suitability model is **immune to the
scale and sign convention of the curvature rasters** — multiplying both by 1000,
or flipping their sign, gives an identical result, because each is normalised
by a percentile of its own distribution and scored by distance from zero. Any
curvature provider will do.

## Very high mountains

The plugin runs at Everest-class relief, but the factory parameters do not, and
until 0.6.0 it did not say so. Two thresholds are absolute, and both are
calibrated for the Serra da Mantiqueira:

* the elevation range, which discards everything above 2600 m;
* the maximum-cost slope, which zeroes the slope score above 50% (26.6 degrees).

On a synthetic Everest scene with median slope near 50 degrees, 83% of the
terrain sat above the maximum-cost slope, so the slope criterion returned zero
almost everywhere and stopped distinguishing one hillside from another. The
suitability raster came out **constant at 1.000 from the 5th to the 95th
percentile** and the run still produced zones, a map and a GeoPackage. It looked
like a result and contained no information.

The plugin now measures both failure modes on every run — the fraction of
terrain saturating the slope criterion, and the amplitude of the suitability
distribution — logs them, and warns with the values this particular scene would
need. On the Everest test it reports 83% saturation, an amplitude of 0.000, and
suggests a maximum-cost slope near 180% and an absolute limit near 280%. With
those, the model recovers: 71% of the area becomes viable and the suitability
spread returns to 0.26.

The thresholds stay absolute on purpose. Calibrating them from the scene's own
percentiles was tested and rejected: it fixes the Himalaya but breaks gentle
terrain, where the 90th percentile of slope is near zero — in a Netherlands
test it produced an invalid parameter, and in Lofoten it would have cut the
viable area from 99% to 52%. Absolute thresholds also keep results comparable
between study areas, which scene-relative ones cannot.

Above 84 degrees of latitude UTM is formally undefined; the plugin still picks a
UTM zone there and PROJ still transforms. Polar work should be checked against a
polar stereographic CRS.

## Watercourses

A route that is excellent on slope and curvature can still be unusable because
it fords a stream every kilometre. On the test area, the route TopoTrail
suggested crossed **24 watercourses over 35 km** — one every 1.5 km — and
nothing in the model knew they existed.

Asking for a hydrography layer would have solved this only for people who have
one. Official hydrography differs by country in scale, licence and availability.
So TopoTrail extracts the drainage network from the DEM you already supplied:
depressions are filled with Priority-Flood, flow is routed with D8, and cells
whose upslope contributing area exceeds a threshold you choose are treated as
channels. Report that threshold; the resulting drainage density is logged
alongside the working cell size so it can be checked against the 1–3 km/km²
typical of humid mountainous terrain.

The network then enters the model in two different ways, on purpose:

- **Potential zones keep the stream margins.** Riparian strips are a sampling
  target — amphibians, riparian forest — so the zones do not lose them. To keep
  margins out, supply the hydrography as a constraint layer. (Up to 1.4.1 the
  zones excluded the drainage strip in "avoid" mode.)
- **The route is informed, not pushed away.** A stream is a line, and every
  route from one valley to the next has to cross one; many real trails also
  follow a stream along its valley. So below a ceiling the drainage does not
  change the cost of the route: each crossing is classed by the **contributing
  area** of the channel, a proxy for its size (hydraulic geometry: channel width
  and discharge grow with drainage area — Leopold & Maddock 1953, USGS
  Professional Paper 252; Faustini, Kaufmann & Herlihy 2009, *Geomorphology*
  108:292–311), and listed:

  | Contributing area | Class | On the route |
  |---|---|---|
  | < 2 km² | headwater stream | listed |
  | 2–10 km² | stream | listed |
  | 10 km² – ceiling | small river, fording depends on the season | listed |
  | above the ceiling (*Largest fordable basin*, default 50 km²) | river | barrier |

  Up to 1.4.1 the three fordable classes cost 2×, 4× and 8×, charged on the
  whole 30 m drainage strip, so walking along a stream cost as much as crossing
  it. Against 62 real trails that made the route worse in 32 and better in 15
  (p = 0.02), and worse in 11 of 13 valley-floor trails.

- **Every crossing is written to its own layer** (`…_travessias.gpkg`): one
  point per event on the channel axis, with the contributing area, the class, the
  length and a warning field. Contacts less than 150 m apart along the route are
  one event, and an event longer than that is reported as a stretch *alongside*
  the watercourse rather than a crossing: a route that follows a stream touches
  its one-cell channel line every few cells (on the Batedor trail, 14 "crossings"
  that were one route walking up the stream valley). This is the safety valve: the DEM knows the size of the
  basin, not today's depth or current. Check each crossing in the field, and
  lower the ceiling if the season or the region calls for it.

Any other vector layer can be used as a constraint, with a buffer — a legally
protected riparian strip, an exclusion around a road, a tenure boundary. Those
follow the mode you choose: exclude outright, or make expensive (8×).

## Bringing in data the DEM does not have

Everything above comes from the DEM. Real planning often needs one thing it
cannot know — stoniness, vegetation cover, an existing cost surface — so any
raster the user has can enter the model as an extra weighted criterion. It is
warped onto the DEM grid, normalised by the 5th and 95th percentiles of its own
distribution over the study area (the unit is unknown and may be a percentage,
an index or a count), and folded into the weighted combination. The user
declares whether high values are good or bad.

Tested on the Parque Estadual das Carnaúbas, Piauí, with SoilGrids coarse-
fragment volume as a stoniness criterion: it covers 99% of the study area,
correlates with slope at only r = 0.36, and moved the selected zone from 17.2%
to 23.1%. An r² of 0.13 is the point — the criterion is carrying information the
topography does not have, which is the only reason to add a criterion at all.
Coverage below 95% raises a warning, because cells the criterion does not reach
are scored without it and are therefore favoured artificially.

## The transitability map

The suitability raster is continuous and relative; the potential-zone vector is
binary and depends on a percentile of the scene. Neither answers the question a
researcher actually asks in front of a map before a field trip: **can I walk
here, or not?**

`*_transitabilidade.tif` answers it with five absolute classes:

| | class | slope | what the terrain does |
|---|---|---|---|
| 1 | Gentle | < 20% | ordinary walking |
| 2 | Moderate | 20–35% | steep walking |
| 3 | Steep | 35–60% | occasional scrambling |
| 4 | Very steep | 60–100% | climbing rather than walking |
| 5 | Escarpment | > 100%, or blocked | a face, or a constraint set to "avoid" |

**The labels describe the slope, not a verdict on the walker.** An earlier
version called class 5 "not walkable", and 25 113 GPS fixes on ground that had
demonstrably been walked falsified that: 5.2% and 6.9% of the two campaigns'
fixes fall in class 4, and the steepest ground actually walked was 115.8%,
inside class 5. The thresholds survived — they are defensible slope strata, and
class 5 really is rare on real tracks — but the wording was rewritten to
describe steepness, and a test now stops the old claim coming back. The full
table is in [`docs/VALIDACAO.md`](docs/VALIDACAO.md).

These five names, and only these, are the ones the software uses: they live in
`i18n/*.json`, in all six languages, and that is the single source. They are
what the legend beside the output raster says and what the diagnostic log
records.

Absolute is the point. A class has to mean the same thing in the Mantiqueira
and in the Andes, or two maps cannot be compared and a field team cannot build
an intuition that transfers. The breaks are a parameter, and they are empirical
modelling decisions like every other constant here — report them.

Two modifiers push a cell one class worse, never better and never to class 5:
**ruggedness** above the scene's 90th percentile, because a boulder field and a
smooth grassy slope at the same inclination are not the same walk; and
**wetness** above the 95th, because a saturated valley floor at 5% can be less
passable than a dry 30% hillside. Those two are scene-relative on purpose —
absolute ruggedness depends on DEM resolution and TWI on basin size, so a fixed
threshold for them would not transfer. The class the legend promises stays
absolute.

The palette and the class labels are written into the output in the active
language, so the map opens in QGIS already readable instead of as a grey ramp
from 0 to 5. They are written **twice**, on purpose. GeoTIFF has no standard
place for category names, so GDAL puts them in the `*.tif.aux.xml` written
beside the raster — that is the copy QGIS reads to build the legend. The same
five labels also go in as GDAL metadata items, `TOPOTRAIL_CLASSE_1` to
`TOPOTRAIL_CLASSE_5`, and those live in the `GDAL_METADATA` tag **inside** the
`.tif`, along with the colour table. So the pair opens with a full legend in
QGIS, and a `.tif` sent on its own still arrives with its colours and still says
what each of them means.

## Walking time instead of an abstract cost

The route model was isotropic: a step cost the same uphill and downhill, which
is the criticism a reader familiar with GRASS `r.walk` will raise first. The
route cost model now offers **Tobler's hiking function**, which is anisotropic
and returns a real unit:

    W = 6 · exp(−3.5 · |S + 0.05|)   km/h,   S = signed rise over run

Maximum speed is not on the flat but on a gentle descent, and that asymmetry is
precisely what an isotropic surface cannot express. Suitability is folded in as
a dimensionless slowdown — perfect terrain costs Tobler time, the worst
terrain three times as much — so the accumulated cost is in hours and is kept
in `custo`. The slowdown, like the ford factors, expresses preference and not
pace: fitted against field tracks it did not predict speed (`docs/VALIDACAO.md`,
6c). So the duration the route carries, `tempo_h`, is Tobler's time along the
chosen line without them. Up to 1.4.1 `tempo_h` was the accumulated cost, which
inflated the duration by 1.10 to 1.91 times (median 1.39) over 51 well-known
trails.

On the test area, at the time, a 36.8 km route came out at 10h15, averaging 3.59 km/h. With
watercourses avoided and the two new criteria enabled, 44.5 km at 15h25 and
2.89 km/h. Those are numbers a field team can plan around; `custo = 1356.70`
was not.

Tobler describes an unburdened walker on an existing path. It is an estimate of
relative effort, not a schedule. Next to it the route carries `tempo_campo_h`,
the same route at a field-survey pace (`FIELD_SPEED_KMH`, by default the
2.4 km/h measured on botanical-inventory tracks in the caatinga); the pace
rescales the duration and never changes the route.

## How well-determined is the route?

A least-cost route is the single cheapest line, and that can hide that it is
barely cheaper than a very different one. On the access trail to the Reserva
Chico Nunes two corridors, 3.9 km and 6.1 km long, cost 5h10 and 5h13 — a 1%
difference — and clipping the DEM 50 m wider was enough to switch from one to
the other. Two options make this visible and controllable.

**Alternatives corridor** (`ROUTE_ALTERNATIVES_PCT`, off by default). Every cell
that lies on some path at most that percentage costlier than the optimum,
computed from the accumulated cost from the origin and to the destination, with
the same anisotropic step model as the route. A narrow corridor hugging the line
means the route is well determined; a corridor that opens into a second valley
means the model does not choose between them, and the field should. The layer
records its area and `afastamento_max_m`, the distance from the route to its
farthest alternative, and the plugin warns when that distance is large. With 2%
of slack the Chico Nunes corridor covers 35 ha within 175 m of the route; the
Batedor trail's covers 465 ha with alternatives 1.1 km away, which is why the
straight line does as well there as the model.

**Working cell** (`WORKING_CELL_M`, automatic by default). A DEM in geographic
coordinates (Topodata, SRTM, Copernicus) is reprojected to UTM, and by default
GDAL picks the cell size and origin from the extent of the clip: two clips of the
same area are resampled onto different cells. Measured on two field trails over
five clip margins between 3.40 and 3.60 km, the route length varied from 3.9 to
6.1 km and from 8.6 to 10.1 km. With a fixed cell of 30 m, aligned to multiples
of itself, the route was identical in all five clips on both trails. The scene
statistics that normalise curvature, wetness and ruggedness are recorded in the
log (`limites_normalizacao`) and can be fixed as well (`CURVH_LIMIT`,
`CURVV_LIMIT`, `WETNESS_LIMIT`, `ROUGHNESS_LIMIT`); in those cases they were not
what moved the route.

To compare clips of the same area, or to reproduce a published route exactly,
fix the working cell and the four limits recorded in the log.

## Two more things the DEM already knows

Both are derived from the DEM, both are weighted **zero by default** so existing
results do not move, and both cost almost nothing to compute.

**Topographic wetness index**, `ln(a / tan β)` (Beven & Kirkby 1979). The flow
accumulation the drainage network needs already gives `a`, so this is nearly
free. High values mark ground that collects water and drains badly — valley
floors, wet headwaters, bogs. That matters twice for a trail: mud underfoot
now, and accelerated erosion later, which is the dominant mechanism of trail
degradation in the literature. On the test area, weighting it at 1.0 moved the
selected zone from 16.3% to 12.3% and from 638 patches to 869: it discriminates.

**Terrain ruggedness**, as the Vector Ruggedness Measure (Sappington et al.
2007): each cell becomes the unit vector normal to the surface, the 3×3
neighbourhood's vectors are summed, and the index is one minus the modulus of
the resultant over the number of normals. Dimensionless, in [0, 1], and **zero
on a plane however steep it is** — that decoupling from slope is the point,
because it separates a smooth grassy hillside from a boulder field at the same
average inclination, which slope alone cannot see. The older Terrain Ruggedness
Index (Riley et al. 1999), the mean absolute elevation difference to the eight
neighbours in metres, is also implemented and is *not* what the model uses: TRI
is not slope-independent — on a perfectly smooth 80% ramp it reads 6.00 m
against 3.36 m on a noisy surface averaging 27%.

## How the model works

TopoTrail combines Boolean constraints — elevation range and maximum slope —
with a weighted linear combination of topographic criteria. Slope is treated as
a cost criterion; curvatures are scored by proximity to less extreme terrain
forms.

Before any spatial calculation the plugin prepares a projected metric working
CRS. If the DEM is in a geographic CRS, the raster centre is used to choose an
appropriate UTM zone automatically. Slope and curvature rasters are validated
against the DEM and, where necessary, aligned to the same grid, resolution,
extent and CRS.

For stricter scientific use, generate slope and curvature beforehand in the same
CRS, resolution, extent and grid as the working DEM. When the plugin has to
align derived rasters, resampling may smooth local terrain extremes, especially
curvature.

If the DEM has no CRS, strict scientific mode blocks processing with a clear
message: the CRS must be assigned at the data source. An internal non-strict
mode is kept only for diagnostics and may assume `EPSG:4326`; scientific use
should keep strict mode enabled and fix the CRS at the source.

Topographic suitability is calculated as:

```text
S = (w_alt·A + w_slope·D + w_curv_h·CH + w_curv_v·CV + w_wet·W + w_rough·R) / Σw
```

where `S` is final suitability, `A` is normalised elevation, `D` is inverted
normalised slope, `CH` and `CV` are curvature scores, `W` and `R` are the
optional wetness and ruggedness scores (both inverted — drier and smoother is
better, both weighted zero unless you ask for them), and `w` are user-defined
weights. Negative weights are rejected and the sum of weights must be greater
than zero.

> **Note on the altitude weight.** It defaults to `0` on purpose. Elevation
> enters the model as a *constraint* — the elevation range — not as a
> preference. Because normalised elevation increases monotonically, any weight
> above zero means literally "the higher, the better for a trail", which is
> rarely the intent.

The relative topographic risk raster is **not** simply `1 - S`. It combines a
slope-risk term with a curvature/roughness term, using slope relative to the
maximum-slope limit and curvature magnitudes normalised by a robust percentile.
Read it as a complementary layer of relative topographic difficulty.

For planning new trails the most direct product is the access-planning workflow:
the suitability raster becomes a cost surface and the plugin searches for a
least-cost route between origin and destination. Potential zones are spatial
context; the route and corridor are the operational outputs. When the objective
is only to reach a point, disabling vector-zone generation speeds processing up
considerably.

Full formulas, the named empirical constants and the normalisation rules are in
[`docs/METODOLOGIA_TOPOtrail.md`](docs/METODOLOGIA_TOPOtrail.md), which describes
version 1.3.0. The published critical review of those choices,
[`docs/METHODOLOGICAL_AUDIT.md`](docs/METHODOLOGICAL_AUDIT.md), audited **version
0.5.0** and is kept as a dated record; its closing section says which of its
recommendations were implemented and when.

## Methodological limitations

- Results depend directly on DEM quality, resolution and acquisition date.
- Slope and curvature values change with spatial resolution.
- Resampling slope and curvature may smooth terrain extremes; prefer
  derivatives already aligned to the DEM.
- The route search uses an 8-connected neighbourhood, so a path at 22.5° to the
  grid axes is up to 8.2% longer than the straight-line distance it represents.
  Compare route lengths with that in mind.
- The inverse cost model, `1 / (S + 0.05)`, is available but not the default: the
  contrast it appears to offer assumes suitability spans [0, 1], and in a real
  scene it does not. On the Serra da Mantiqueira test scene the 5th and 95th
  percentiles of suitability were 0.49 and 0.77, so cost between them varies by a
  factor of 1.5 — too flat to make deviating worthwhile. The exponential model,
  `exp(k(1 - S))`, keeps the contrast regardless of how compressed the
  distribution is, and `k` becomes an explicit control over how far it is worth
  deviating. The walking-time model, which is the default, draws most of its
  discriminating power from the gradient term rather than from suitability.
- The drainage network is computed on a grid capped for responsiveness, so a
  channel is never narrower than that working cell. A requested setback smaller
  than the working cell has no practical effect; the plugin says so.
- The route search is confined to a rectangle around origin and destination,
  expanded by the search margin. A globally cheaper path that leaves that
  rectangle will not be found.
- A least-cost route can be ill-determined: when two corridors cost almost the
  same, a minimal change in the input switches between them. Read the
  alternatives corridor, not only the line, and fix the working cell when
  comparing DEM clips (see *How well-determined is the route?*).
- The 8-neighbour grid quantises route direction to multiples of 45°, which
  slightly overestimates the length of diagonal, staircase-like paths.
- Some cost, risk and normalisation constants are empirical modelling decisions
  and should be reported when the results are published.
- User-defined weights require methodological justification.
- Topographic suitability does not replace field validation.
- Vegetation, hydrology, land tenure, legal restrictions, roads, existing
  trails, pastures and environmental constraints are not considered.
- KML is a visualisation format; prefer GeoPackage for analysis.

## Cartographic interpretation

Use the suitability raster as a semi-transparent layer over satellite imagery or
a base map. Vector zones are a generalisation of the raster above the selected
threshold, so they can look fragmented when the minimum-area filter is too low.
For presentation maps, raise the minimum area and prefer GeoPackage. For field
access planning, prioritise the suggested route and corridor.

In high mountains, keep elevation-band balancing enabled. It prevents a single
global threshold from selecting only low, gentle terrain, preserving the best
relative cells within each elevation band.

## Documentation

| Document | Contents |
|---|---|
| [`exemplo/README.md`](exemplo/README.md) | A worked example you can run: small synthetic DEM, three points, one script, and the output values to check against |
| [`docs/USUARIO_TOPOtrail.md`](docs/USUARIO_TOPOtrail.md) | Step-by-step user guide |
| [`docs/METODOLOGIA_TOPOtrail.md`](docs/METODOLOGIA_TOPOtrail.md) | Formulas, constants, normalisation |
| [`docs/METHODOLOGICAL_AUDIT.md`](docs/METHODOLOGICAL_AUDIT.md) | Critical review of the modelling choices — audits version 0.5.0, kept as a record, with a closing section on what was implemented since |
| [`docs/VALIDACAO.md`](docs/VALIDACAO.md) | What field GPS tracks said about the empirical constants, with the plugin version behind each figure |
| [`tests/README.md`](tests/README.md) | The two test suites, why they are two, and how to run each |
| [`docs/qgis4/`](docs/qgis4) | QGIS 4 / Qt6 migration notes and manual checklist |
| [`docs/pt_BR/`](docs/pt_BR) | Portuguese reference copies of all of the above |

## Support

Open an [issue](https://github.com/LuanCortesM/Topotrail/issues). There are
templates for bug reports, methodological questions and feature requests.

When something fails, attach the `*_diagnostico_topotrail.log` file the plugin
writes next to your output. It is by far the most useful thing you can send.

## Contributing

Contributions are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for the
development setup, the checks that run on every pull request, and what a good
bug report contains. Continuous integration runs the unit tests without QGIS
(Python 3.9 and 3.12, with and without SciPy) and the integration suite inside
the official QGIS 3.22, 3.44 LTR and 4.2 images: the Processing algorithm end
to end, the four-step window driven as a user drives it, the reproducible
example, and the packaged zip installed and loaded the way the Plugin Manager
does it. Participation is governed by the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Citing TopoTrail

Every release is archived on Zenodo. Cite the version you used:

> Maciel, L. S. C. (2026). *TopoTrail: a QGIS plugin for terrain-based field
> survey planning and topographic coverage assessment* (version 1.6.0)
> [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24879084

The concept DOI
[10.5281/zenodo.20295565](https://doi.org/10.5281/zenodo.20295565) always
resolves to the latest archived version. Machine-readable metadata is in
[`CITATION.cff`](CITATION.cff); GitHub renders a ready-made citation from it in
the sidebar.

```bibtex
@software{maciel_topotrail_2026,
  author    = {Maciel, Luan da Silva Cortes},
  title     = {TopoTrail: a QGIS plugin for terrain-based field survey planning and topographic coverage assessment},
  version   = {1.6.0},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24879084},
  url       = {https://github.com/LuanCortesM/Topotrail}
}
```

## Configuration and security

TopoTrail requires no API keys, tokens or environment variables.

Never commit real credentials, `.env` files, access tokens, private keys,
certificates, local QGIS profiles, field datasets or generated analysis outputs.
If a future integration needs configuration through environment variables,
commit only a `.env.example` with placeholder values.

## Credits

**Developer:** Luan da Silva Cortes Maciel — cited as MACIEL, L. S. C.

**Advisor:** Leandro Freitas

**Context:** developed as a product of the author's master's research in
Biodiversity in Protected Areas, associated with the Escola Nacional de Botânica
Tropical and the Instituto de Pesquisas Jardim Botânico do Rio de Janeiro.

**Associated project:** Herpeto Mantiqueira.

**Field data:** the caatinga GPS tracks behind the empirical calibration in
[`docs/VALIDACAO.md`](docs/VALIDACAO.md) were recorded by **Sabrina Barros da
Silva** during the botanical inventory of her own dissertation, belong to her,
and were shared for analysis and for testing this plugin; the Serra da Mantiqueira tracks are from
the author's own campaigns. Neither set is redistributed with the code, because
both carry species occurrence localities.

**Contact:** herpetomantiqueira@gmail.com — the project address rather than a
personal one, so it outlives changes of institution.

## Use of AI assistance

Parts of this software were written with assistance from a large language model
(Claude, Anthropic), used as a programming tool: drafting and refactoring code,
writing documentation, and running the verification described throughout this
README. Every change was reviewed, tested and accepted by the author, who is
responsible for the methodological decisions and for the correctness of the
result.

No language model is listed as an author. Authorship carries accountability —
answering for the work, responding to review, being contactable — and a tool
cannot hold it. This is also the position of JOSS, the ICMJE and COPE.

No AI component runs inside the plugin. Nothing in the analysis pipeline calls a
model, requires a network connection, or behaves non-deterministically: the same
inputs and parameters produce the same outputs, which is why every run writes a
diagnostic log recording the plugin version, the versions of its dependencies,
and every parameter used.

## Changelog

The full, per-version changelog lives in [`metadata.txt`](metadata.txt) and is
what the QGIS plugin repository shows; [`CHANGELOG.md`](CHANGELOG.md) lists each
change of 1.4.0 onwards on its own line. In short:

- **1.6.0** — New product: the topographic coverage table of the access
  zones (`…_cobertura.xlsx`), band by band for elevation, north/south aspect
  and topographic wetness index, written next to the other products.
- **1.5.5** — Progress messages, warnings and errors follow the chosen
  language (they were in Portuguese only), with each language's number
  separators.
- **1.5.4** — The route warns when it goes a long way round terrain steeper
  than the maximum slope, and gives the limit that would allow the shorter
  route; the route itself does not change.
- **1.5.3** — The minimum patch area of the access zones is automatic by
  default (0.05% of the analysed area, 1 to 50 ha), so the zones of a
  10,000 ha protected area no longer leave the steep middle elevations out.
- **1.5.2** — Packaging only: the zip no longer ships the developer's Flake8
  configuration, so the QGIS plugin repository validates it as plain Validated.
- **1.5.1** — The window fits the screen (on laptops with display scaling the
  Continue button could fall below the taskbar) and opens centred on QGIS. New
  Report a problem button: versions, last error and the end of the log go along,
  by e-mail to the author or as a filled-in GitHub bug form. The About box says
  how to cite, with the Zenodo DOI. Reviewed in the six languages.
- **1.5.0** — Tested on 35 real trails, from walking paths to alpine routes.
  Default maximum slope 85% instead of 55% (all walking trails connect; cable
  and via ferrata sections are left out by default). Drainage on by default,
  informing the route instead of pushing it away from streams, with crossings
  and stretches alongside streams listed. Zones keep stream margins. Route
  duration is Tobler time along the route. A failed route no longer takes the
  zones with it. New zone representativeness report.
- **1.4.1** — Tested on fifteen reliefs around the world and on the fifteen
  field tracks. The sea, lakes and reservoirs that global DEMs flatten no longer
  look like ideal walking terrain; a route that cannot connect its points now
  says which maximum slope connects them; an empty zone mask (altitude range
  outside the DEM) no longer stops the whole run.
- **1.4.0** — Runs the same on any computer: SciPy becomes optional (NumPy
  fallback with identical results), the example and validation scripts run on
  Windows, Linux and macOS, the algorithm works from `qgis_process`, and CI tests
  the plugin inside real QGIS 3.22, 3.44 and 4.2. Window: the log no longer
  touches the interface from the worker thread, cancelling no longer ends in an
  error, unloading closes the window. GDAL older than 3.7 no longer keeps
  exceptions switched on for the whole QGIS session. New: alternatives corridor,
  fixed working cell and fixable normalisation limits; field pace as a
  parameter; walking time no longer printed as "4h60".
- **1.3.0** — Corrections from six independent audits of the code and of the
  chapter describing it: a diagonal A\* step now exists only where there is room
  to pass outside it (the route used to slip through the vertex between two
  impassable cells, and diagonal drainage crossings were free and unlisted);
  plan curvature moves from Moore et al.'s contour curvature, which diverges on
  flat ground, to Mitášová & Hofierka's tangential curvature; writing an output
  into an existing GeoPackage no longer deletes the file; and a series of
  silences the audit measured are now spoken.
- **1.2.0** — Accumulated climb now sums the ascents instead of reporting the
  range to the highest point; the diagnostic log records the cost model actually
  used and all seven weights; memory ceiling for large DEMs; the Processing
  toolbox now opens on the walking-time cost model.
- **1.1.x** — Graded river crossings by contributing area, with a crossings
  layer; repository-scanner hygiene (Bandit, Flake8, Qt6 enum check).
- **1.0.0** — First stable release after an end-to-end battery on three regions;
  watercourses stop being an absolute wall for the route.
- **0.14** — Adversarial audit of mathematics, geography and languages: 26
  findings fixed (NoData-edge slopes, non-metric CRSs, rotated grids, custom
  output CRSs, untranslated Processing help, among others).
- **0.13** — Zero external dependencies (GDAL/OGR replaces geopandas/shapely);
  interface type scale and language bindings fixed.
- **0.12** — QGIS 4 / Qt6 verified by building the window under PyQt6.
- **0.10–0.11** — Six languages; redesigned four-step wizard.
- **0.8** — Multiple destinations, with exact optimal ordering.
- **0.7** — First empirical validation against 224 km of field GPS tracks;
  route constants calibrated on route geometry.
- **0.6** — Only the DEM is required; watercourses, wetness, ruggedness and
  transitability derived from it; Tobler walking time.
- **0.5** — English documentation; QGIS 4 groundwork.
- **0.4** — Initial public beta.

## Licence

MIT — see [`LICENSE`](LICENSE).
