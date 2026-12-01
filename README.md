# Rooftop Detection: Bremen Solar Potential

Project 5, MDSSB-DSAI-01 Digital Transformation of Organizations, Fall 2026.

Instance segmentation of rooftops in Bremen orthophotos, used to estimate total
roof area and annual solar energy potential.

## Data

Provided by the project owner, already chipped and labelled in YOLO segmentation
format.

| Folder | Chips | Labels |
| --- | --- | --- |
| `images/train` | 37,681 | yes |
| `images/val` | 8,074 | yes |
| `images/unknown` | 8,075 | **no, these are what we predict** |

- Chips are **512 × 512 px**, cut from 5000 × 5000 orthophotos with **no resizing**;
  incomplete edge chips were discarded, giving 81 chips (9 × 9) per tile
- **1 pixel = 10 cm**, so one chip covers 51.2 × 51.2 m = **2,621.44 m²**
- One class: `0` = roof
- ~10% of labelled chips are empty, kept deliberately as negative examples
- Size on Kaggle: 18.59 GB, 99.6k files

Sources:

- Imagery: [ATKIS DOP10 Land Bremen](https://metaver.de/trefferanzeige?docuuid=da0da45b-b28a-44c6-b15c-413cbc990307&provider=hb%3Bhe&metadata_group=3%3B4%3B2&type=opendata), flown March 2025
- Polygons: [ALKIS Liegenschaftskarte Stadt Bremen](https://www.geoportal.de/info/b46d50b5-10f5-4b93-9801-9404a1e4b631), `GebaeudeBauwerk.shp`, last updated August 2026

## Data verification

Every one of the 45,755 label files in `train` and `val` was checked:

| | train | val |
| --- | --- | --- |
| label files | 37,681 | 8,074 |
| polygons | 286,988 | 61,718 |
| malformed lines | 0 | 0 |
| coordinates outside 0 to 1 | 0 | 0 |
| empty (negative) chips | 4,057 (10.8%) | 815 (10.1%) |
| polygons touching a chip edge | 54.3% | 54.7% |

A polygon counts as touching the edge when its bounding box comes within 0.002 of
the chip boundary, about one pixel of 512. `analyse_results.py` uses 0.005, about
2.5 pixels, which gives 55.0% across both splits combined.

## Results

### Model selection

Four training runs were made, each testing one change. All used two Tesla T4s on
Kaggle and were evaluated on the provided validation split.

| Run | mask mAP50 | mask mAP50-95 | mask R | box mAP50 | training h |
| --- | --- | --- | --- | --- | --- |
| yolo11n-seg, 30 ep, 512 px | 0.6362 | 0.4080 | 0.565 | 0.6623 | 4.70 |
| yolo11s-seg, 18 ep, 512 px | 0.6574 | 0.4432 | 0.580 | 0.6716 | 3.17 |
| **yolo11s-seg, 30 ep, 512 px** | **0.6661** | **0.4523** | **0.588** | 0.6809 | 4.87 |
| yolo11s-seg, 22 ep, 640 px, mask_ratio 2 | 0.6626 | 0.4439 | 0.581 | 0.6840 | 6.80 |

Every metric above is the final `model.val()` pass, which ultralytics prints to
four decimals, not the end-of-training row, which it prints to three. The two
differ in the last digit because the final pass reloads `best.pt` and re-runs
NMS: for the selected run the end-of-training row reads 0.452 where the final
pass reads 0.4523, and the last training epoch in
`results/training_rooftop_s30.csv` reads 0.45297. The raw log lines for all four
runs are in `results/run_logs.txt`.

Training hours are the figure each run's log reports as "N epochs completed in
X hours". Whole-job time, which is what Kaggle bills, is higher because it
includes mounting the dataset and the final validation pass.

Three hypotheses were tested. Two held, one did not.

| Change | Expected | Result |
| --- | --- | --- |
| nano to small model | more capacity helps | confirmed, +0.021 mAP50 |
| 18 to 30 epochs | the cosine schedule cut training short | confirmed, +0.009 mAP50 |
| 512 to 640 px with sharper masks | more resolution helps mask boundaries | refuted, -0.008 mAP50 |

The third result is worth stating plainly. At 640 px the box scores rose (+0.003
mAP50) while the mask scores fell. Compared epoch for epoch the two runs were
level, with 640 px costing 17.6 minutes per epoch against 9.75. Upscaling 512 px
chips adds interpolated pixels, not detail, so the box head gains spatial room to
place a rectangle while the mask head gains nothing to trace. Precision rose to
0.769 and recall fell to 0.581: the model became more cautious about what it
called a roof, which is the wrong direction for an area estimate that already
undercounts.

**Final model: yolo11s-seg, 30 epochs, imgsz 512, batch 24.** Augmentation was
adapted for nadir imagery: `degrees=180`, `flipud=0.5`, `scale=0.25`, since a
roof seen from above has no correct orientation and every chip is at exactly
10 cm per pixel.

| | P | R | mAP50 | mAP50-95 |
| --- | --- | --- | --- | --- |
| Box | 0.758 | 0.594 | 0.681 | 0.491 |
| Mask | 0.758 | 0.588 | 0.666 | 0.453 |

The per-epoch record of this run is in `results/training_rooftop_s30.csv`. It
converged: the last five epochs added 0.0014 mask mAP50 and the last three
added 0.0004. Validation segmentation loss was still falling at epoch 30
(2.1038, then 2.1014, then 2.1006), and the training and validation losses
ended 0.071 apart, so the model was not overfitting. The learning rate had
annealed to 0.00038 by then, down from a peak of 0.0297, so what stopped the
improvement was the cosine schedule reaching its end, not the model running out
of capacity.

Epochs 2 and 3 score below epoch 1 (0.437 and 0.466 against 0.502). That is the
warmup period, where the learning rate is deliberately raised from near zero to
its peak.

### Rooftop area

Total across all 53,830 chips, which cover 141.11 km² of ground:

| Source | Chips | Polygons | Area |
| --- | --- | --- | --- |
| train labels | 37,681 | 284,075 | 19.005 km² |
| val labels | 8,074 | 61,080 | 4.100 km² |
| predicted, unknown | 8,075 | 53,834 | 4.038 km² |
| **Total** | **53,830** | **398,989** | **27.143 km²** |

That is **19.2% of the ground analysed**. This is the roof fraction of the
sampled chips, not of Bremen: the chips are a biased sample of the city, as set
out under "The sample is biased toward built-up areas".

All figures are merged areas: duplicate polygons dropped, overlaps counted once.

### The answer does not depend on the method

Three different models were run through the identical prediction pipeline:

| Model | predicted area at conf 0.25 |
| --- | --- |
| yolo11n, 30 ep | 3.992 km² |
| yolo11s, 18 ep | 4.025 km² |
| yolo11s, 30 ep | 4.038 km² |

A spread of 1.2% across a 4.7% range of model accuracy.

### Confidence threshold

The mAP scores do not depend on a confidence threshold but the predicted area
does, so the sensitivity was measured rather than assumed.

| conf | polygons | empty chips | summed km² | merged km² |
| --- | --- | --- | --- | --- |
| 0.05 | 129,509 | 819 | 7.442 | 4.567 |
| 0.10 | 89,917 | 884 | 6.171 | 4.344 |
| 0.15 | 72,371 | 936 | 5.516 | 4.216 |
| **0.25** | **53,834** | **1,026** | **4.745** | **4.038** |
| 0.40 | 39,539 | 1,151 | 4.007 | 3.787 |
| 0.50 | 33,187 | 1,296 | 3.614 | 3.551 |

Between 0.15 and 0.40 the merged area moves 10.6%. The summed column moves by a
factor of two over the same range, which is why merging is not optional: at
conf 0.05 the summed figure is 1.63 times the merged one, meaning 63% of it is
the same square metres counted more than once.

Taken together, the headline figure is insensitive to both the model and the
threshold, which is a stronger claim than any single accuracy score.

### Roof sizes

One line per labelled polygon, one per detection above confidence 0.25:

| Group | n | mean m² | median m² | p95 m² |
| --- | --- | --- | --- | --- |
| labels | 345,155 | 73.1 | 24.4 | 251.5 |
| predicted | 53,834 | 88.1 | 37.0 | 301.9 |

**The labelled median is 24.4 m² and the predicted median is 37.0 m², 52%
larger.** The model also finds fewer shapes per chip: 6.67 against 7.54 in the
labels, 12% fewer. Both point the same way, that the model skips small
structures.

Means are much larger than medians on both sides because 55% of labelled
polygons touch a chip edge, so they are fragments cut by the tiling rather than
whole buildings, and the buildings most likely to be cut are the large ones. On
the label side the effect can be measured directly:

| Group | n | mean m² | median m² | p95 m² |
| --- | --- | --- | --- | --- |
| labels, interior | 155,368 | 43.3 | 24.1 | 136.3 |
| labels, touching edge | 189,787 | 97.5 | 24.7 | 415.8 |

Edge cutting barely moves the median (24.1 against 24.7) but more than doubles
the mean (43.3 against 97.5). Medians are therefore the safe statistic here, and
the 52% gap above is measured on medians.

The same split is not reported for the predictions, and the reason is worth
stating. When a predicted outline crosses itself, `buffer(0)` repairs it by
splitting it into separate pieces, and `predict_unknown.py` writes each piece as
its own line. The written files therefore hold 60,236 lines for 53,834
detections, and 4,491 of those lines are under 1 m² against only 164 real
detections that small. The grouping cannot be recovered from the files, so the
predicted figures above are counted per detection from `detections.csv`,
written by the prediction run. The area result is unaffected, because
overlapping shapes in a chip are merged before being measured.

The detection confidences explain why. Median confidence by roof size:

| area decile | range m² | median confidence |
| --- | --- | --- |
| 1 | 0 to 9 | 0.394 |
| 3 | 15 to 20 | 0.497 |
| 5 | 27 to 37 | 0.611 |
| 7 | 51 to 66 | 0.797 |
| 10 | 162 to 2,611 | 0.760 |

Confidence rises with size and flattens above roughly 50 m². The model is not
blind to small structures, it is uncertain about them, and a 0.25 threshold then
discards most of them. 58.4% of all detections fall below 0.25 and their median
size is 14.3 m² against 37.0 m² above it.

This costs little area. Lowering the threshold from 0.25 to 0.15 adds 18,537
polygons and only 0.178 km², 4.4%. The label check also found that polygons on
non-roof structures such as pipes, fans and plant equipment were among the
smallest, so discarding low-confidence small detections removes some of them.

### Where the rooftop is

Chip filenames carry their position: `dop10rgb_32_4955_58875_...` is easting
495,500 m, northing 5,887,500 m in EPSG:25832. Verified by the 500 m spacing
between consecutive tiles. Roof area was therefore aggregated per tile and
mapped (`roof_density_map.png`, `tile_density.csv`).

Rooftop area is strongly concentrated:

| Densest share of tiles | Share of total roof area | Lift |
| --- | --- | --- |
| 5% | 17.3% | 3.5x |
| 10% | 30.3% | 3.0x |
| 25% | 59.1% | 2.4x |
| 50% | 90.1% | 1.8x |

**Half of the rooftop area sits in 281 tiles, 70 km², a fifth of the land. 80%
sits in 574 tiles, 144 km².** A further 282 tiles (70.5 km², 19.7% of the tiled
area) contain no detected rooftop at all.

For a planner this is the operative result. A single city total gives no
guidance; a ranked list of 500 m squares does.

### The sample is biased toward built-up areas

Extrapolating each tile's own density to its full 0.25 km² gives **45.03 km² of
rooftop across the 358.75 km² of tiled area, a fraction of 12.6%**. The chips
analysed measure 19.2%.

The two disagree because the sampling is not uniform. Dense tiles were sampled
heavily, many with the full 81 chips, while sparse and rural tiles received 3 to
15. A uniform sample would be 37.5 chips per tile. Averaging over chips
therefore weights built-up areas more than averaging over tiles.

**19.2% is the roof fraction of the area analysed, not of Bremen.** Reported
figures should be read as follows:

| Figure | Meaning | Confidence |
| --- | --- | --- |
| 27.143 km² | roof within the 141.11 km² of chips analysed | directly measured |
| 19.2% | roof fraction of those chips | measured, not a city-wide rate |
| ~45 km² | roof across the 358.75 km² tiled area | indicative, extrapolated per tile |
| 12.6% | roof fraction of the tiled area | indicative, same caveat |

### Solar potential

Two numbers had to be looked up. Both were taken on 18 November 2026 and both
are cited, because they decide the final energy figure.

**Panel power density, 0.2202 kWp/m².** Jinko Tiger Neo JKM440N-54HL4R-B:
440 W, 1762 x 1134 x 30 mm, 22.02% module efficiency, 22 kg. Datasheet
JKM425-445N-54HL4R-B-F1.1C1.2-EN. The module is 1.762 x 1.134 = 1.9981 m², so
0.440 kW / 1.9981 m² = 0.2202 kWp/m². That equals the quoted 22.02% module
efficiency, which it must, since efficiency is power per square metre at the
1000 W/m² standard test condition. The two agreeing is the check.

**Specific yield, from PVGIS 5.3.** Location 53.0793 N, 8.8017 E, elevation
17 m. 1 kWp crystalline silicon, 14% system loss, slope and azimuth optimised.
Radiation database PVGIS-SARAH3, meteorology ERA5, 2005 to 2023, horizon shadows
included from the DEM.

| Mounting | kWh/kWp/y | SD | Optimal slope | Optimal azimuth | Total loss |
| --- | --- | --- | --- | --- | --- |
| free-standing | 998.45 | 53.78 | 40° | -4° | 19.91% |
| building-integrated | 965.59 | 51.02 | 39° | -4° | 22.55% |

Azimuth -4° means 4° east of due south. Free-standing is used for the headline
figure: a rooftop retrofit sits on rails with an air gap behind the panel, which
is what PVGIS means by free-standing. Building-integrated means built into the
building skin, so the panel runs hotter and its temperature loss is 8.77%
against 5.66%.

**Result on the 27.143 km² measured.**

| Mounting | Coverage | Capacity GWp | Energy TWh/y |
| --- | --- | --- | --- |
| free-standing | 100% | 5.977 | 5.968 |
| free-standing | 70% | 4.184 | 4.177 |
| free-standing | 50% | 2.989 | 2.984 |
| free-standing | 30% | 1.793 | 1.790 |
| building-integrated | 100% | 5.977 | 5.771 |
| building-integrated | 70% | 4.184 | 4.040 |
| building-integrated | 50% | 2.989 | 2.886 |
| building-integrated | 30% | 1.793 | 1.731 |

**The reported figure is 5.977 GWp installed and 5.968 TWh per year**, at 100%
coverage and free-standing mounting, which is what the project owner specified
(Stefano Pinto, 30 September 2026: assume every roof is fully suitable).

That is a ceiling, not an estimate. No real roof is fully covered. Chimneys,
windows, dormers, walkways, edge clearance, shading and north-facing slopes all
remove area, which is why the coverage column is there. A realistic retrofit
share would land in the 30% to 70% rows.

Two limits carry over from the area result and apply to every row. The figure
covers the 141.11 km² of chips analysed, not Bremen, and the chips
over-represent built-up areas. And the area is a 2D footprint: a pitched roof's
surface is larger by 1/cos(pitch), but only its sun-facing slope is usable, so
the footprint is the closer proxy for usable area.


## Pipeline

```
check_dataset.py      verify counts, labels, coordinate ranges
      ↓
train.py              YOLO-seg, imgsz=512, Kaggle GPU
      ↓
predict_unknown.py    predict the 8,075 unlabelled chips
      ↓
compute_area.py       all polygons → m²
      ↓
solar_potential.py    area → capacity → annual kWh
```

`analyse_results.py` runs after compute_area.py and produces the roof size
comparison, `tile_density.csv` and `roof_density_map.png`.

`make_tile_split.py` is not part of this chain. It builds the tile-disjoint
split used to measure the leakage. See Known issues.

## Running it

The script defaults are the settings that produced the reported numbers, so the
commands below reproduce them.

```bash
pip install -r requirements.txt

python src/check_dataset.py --root dataset

# smoke run first, before spending GPU quota
python src/train.py --data dataset/dataset.yaml --epochs 2 --fraction 0.02

# the reported model: yolo11s-seg, 30 epochs, 512 px, 4.87 h on two T4s
python src/train.py --data dataset/dataset.yaml

python src/predict_unknown.py \
    --weights runs/segment/rooftop-s30/weights/best.pt \
    --images dataset/images/unknown \
    --output predictions/unknown \
    --csv results/detections.csv

python src/compute_area.py \
    --labels dataset/labels/train dataset/labels/val predictions/unknown \
    --output results/roof_areas.csv

python src/analyse_results.py \
    --labels dataset/labels/train dataset/labels/val \
    --predictions predictions/unknown \
    --outdir results

python src/solar_potential.py
```

To reproduce the leakage measurement, a separate training run:

```bash
python src/make_tile_split.py --root dataset --work /kaggle/working/data_tile

python src/train.py --data /kaggle/working/tile_disjoint.yaml \
    --epochs 20 --name tile-split

python src/make_tile_split.py --evaluate runs/segment/tile-split/weights/best.pt
```

## Area conversion

```
chip side = 512 px × 0.1 m/px = 51.2 m
chip area = 51.2² = 2,621.44 m²
area_m²   = normalised polygon area × 2,621.44
```

## Known issues

**The provided split leaks, and the leak was measured.** Train, validation and
unknown were sampled at the individual chip level, so chips from the same aerial
photo appear in more than one split. 1,253 of 1,254 validation tiles (99.9%) also
appear in training, and all 1,275 unknown tiles do.

To quantify the effect, one model was trained on chips from 85% of the tiles and
then validated twice: once on held-out chips from tiles it had seen, and once on
chips from tiles it had never seen. Same model, same training, same data volume.
The only difference is whether the tile was familiar.

| Validation set | mask mAP50 | mask mAP50-95 |
| --- | --- | --- |
| chips from seen tiles | 0.6408 | 0.4226 |
| chips from unseen tiles | 0.6301 | 0.4168 |
| gap | +0.0107 | +0.0058 |
| relative | +1.7% | +1.4% |

The log for this run was not retained, so the two scores above are transcribed
from it rather than reproduced from a file. The experiment is repeatable:
`make_tile_split.py` rebuilds the identical split from seed 42, and its
`--evaluate` mode scores a model on both validation sets. The logs that were
retained, for the four model selection runs, are in `results/run_logs.txt`.

**The optimism is about 1.7%, not the large effect the 99.9% figure suggests.**
Sharing a tile means sharing the flight, the season and the lighting, but a
512 px chip is a small piece of a 5000 px photo, so neighbouring chips mostly
contain different buildings.

Applying that gap to the reported model, mask mAP50 0.666 on the provided split
corresponds to roughly **0.655 on genuinely unseen ground**, and mAP50-95 0.452
to roughly 0.446.

Caveat on the comparison: the tile-split model was trained on 27,134 chips for
20 epochs rather than 37,681 for 30, so its absolute scores are lower than the
reported model's. The gap between its two validation sets is the measurement,
not its absolute level.

**The chips are a sample, not a map.** The 53,830 chips come from 1,434
orthophoto tiles. A complete tiling would be 116,154 chips, so the dataset holds
46.3% of them. The chips cover 141.11 km2 against 358.75 km2 of tile footprint.
All figures therefore describe the area analysed, not the whole city. Scaling up
would assume the unsampled chips have the same roof density as the sampled ones,
which is not the case (see the sampling bias section).

**Polygons are footprints, not roof surfaces.** The roofs in these images are
pitched, so the true surface is larger than the footprint, by 1/cos(pitch), about
22% at a 35 degree pitch. We report footprint, because pitch cannot be measured
from a nadir image and any correction factor would be invented. Note also that
only the south facing slope of a pitched roof is viable for photovoltaics, so
footprint is a closer proxy for usable area than total roof surface would be.

**Interior courtyards are not excluded.** Only each building's exterior ring is
in the labels, so courtyard buildings count as solid. Slight overestimate.

**Half the polygons are under 25 m².** The source layer is *Gebäude/Bauwerk*,
which includes garages, sheds and allotment structures. They account for only
6.6% of the total area.

**Imagery and polygons are 17 months apart** (March 2025 vs August 2026), so
some labels may not match what is visible.

**Measured label error rate: 8.5%** (17 bad chips in a random sample of 200,
five rounds of 40, 95% confidence interval 5.4% to 13.2%). Of the 17, eleven had
a polygon on something that is not a roof and six had a roof with no polygon.
Four of the eleven were on a fan, a pipe, a machine and an unnamed structure,
which is the source layer doing what its name says: *Gebaeude/Bauwerk* covers
structures, not only buildings. The rate fell from 15% in the first two rounds to
4.2% in the last three (Fisher exact p = 0.009), which is more likely to be the
reviewer changing than the data changing, so 8.5% should be read as a lower bound.

**Duplicate polygons in the labels.** 2,913 duplicate lines in train and 638 in
val, about 1.0% of polygons in each split. Ultralytics reported these as
affecting 577 of the 8,074 validation chips. `compute_area.py` drops exact
duplicates before measuring.

**Labelled polygons overlap each other by 8.4% of their area** (8.6% in val).
ALKIS building footprints should not overlap. The cause was established by
`containment_test.py`: for every overlapping pair in 6,000 random training
chips, the intersection was divided by the area of the smaller polygon.

| intersection over smaller polygon | pairs | share |
| --- | --- | --- |
| 0.99 and above, contained | 6,652 | 91.7% |
| 0.90 to 0.99 | 17 | 0.2% |
| 0.50 to 0.90 | 44 | 0.6% |
| 0.10 to 0.50 | 37 | 0.5% |
| below 0.10, edge contact | 505 | 7.0% |

Median ratio 1.000. In 91.7% of cases one polygon lies entirely inside another,
so this is not an artefact of the chipping, which would produce edge contact and
accounts for only 7%.

The sizes say what is contained. The inner polygon has a median area of 11.2 m²
against 24.5 m² for all labelled polygons, the outer has a median of 99.9 m²,
and 47% of inner polygons are under 10 m². The inner is typically 12.5% of the
area of the shape around it.

Small structures recorded on top of large buildings, which is what the label
check found by eye when it identified a fan, a pipe and a machine. The overlap
and the label errors have one cause: *Gebaeude/Bauwerk* records roof plant as
its own structure. Merging before measuring is therefore the correct treatment,
not merely a convenient one, and it removes 1.75 km² of double counting in the
training split.

## Notebooks

Three notebooks. Prediction and analysis live in `src/` so there is one version
of each step rather than two that can drift apart.

- `kaggle_setup_and_smoke_test.ipynb`: GPU check, dataset check, 2-epoch smoke
  run, area conversion sanity check
- `label_quality_check.ipynb`: no coding required; displays chips with their
  polygons overlaid so mismatches can be counted by eye
- `train_full.ipynb`: the Kaggle notebook for the **first** training run,
  `yolo11n-seg` at 30 epochs and 512 px, batch 32, patience 8, run name
  `rooftop-full`. It predates `src/train.py` and does not carry the cosine
  schedule or the nadir augmentation settings that the selected model used, so
  it reproduces run 1 of the model selection table, not the reported model. Kept
  as the record of how that run was launched.

## Things that will break this

- **`imgsz` must be 512.** The YOLO default of 640 silently upscales every chip.
- **`/kaggle/input` is read-only** and ultralytics writes a `labels.cache` next
  to the labels. Copy the labels into `/kaggle/working` and symlink the images,
  otherwise every run rescans 45,755 label files.
- **The solar constants decide the headline figure.** `solar_potential.py` holds
  the panel power density and the PVGIS yield, with their sources in the
  docstring. Changing either changes the energy result.
