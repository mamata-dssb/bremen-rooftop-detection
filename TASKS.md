# Who does what

Two members. The group started with three. The third member left in October 2026
without delivering their work package, and those tasks were redistributed between
the remaining two. This is recorded here and in the contribution statement.

## Deadlines

Confirmed by Michalke on 16 November 2026.

| What | When |
| --- | --- |
| In person session at D-Forge | Saturday 21 November, 10:00 |
| No session | Thursday 19 November |
| Report due | Wednesday 3 December, 23:59 |
| Presentation delivered in person | Wednesday 3 December, class runs 08:30 to 13:45 |

Each presentation gets 20 minutes in total, 5 of which are discussion. So about
15 minutes of talking, which is roughly 12 slides.

Michalke will not give feedback on anything sent to him less than 24 hours
before the deadline. To get any feedback the draft has to reach him by
2 December at the latest, and earlier to be useful.

## Mamata: model, analysis, results

### Done

| Task | Output |
| --- | --- |
| Project setup | private GitHub repository, all code and notebooks |
| Kaggle setup | 2x Tesla T4, 30 h per week quota |
| Dataset uploaded to Kaggle | 18.59 GB, 99.6k files, private |
| Dataset verification | all 45,755 label files read: 0 malformed lines, 0 coordinates outside 0 to 1 |
| Negative chips counted | 4,057 train (10.8%), 815 val (10.1%) |
| Edge polygons counted | 54.3% train, 54.7% val |
| Duplicate polygons found | 2,913 train, 638 val, about 1.0% of each |
| Label overlap measured | 8.4% train, 8.6% val of summed polygon area |
| Split leakage found | 1,253 of 1,254 val tiles and all 1,275 unknown tiles also appear in training |
| Smoke test | 2 epochs on 2% of the data, pipeline proven end to end |
| Training, 4 runs | nano 30 ep, small 18 ep, small 30 ep, small 22 ep at 640 px |
| Model selected | yolo11s-seg, 30 epochs, 512 px: mask mAP50 0.6661, mAP50-95 0.4523 |
| Augmentation adapted for nadir imagery | degrees 180, flipud 0.5, scale 0.25 |
| Leakage measured | tile-disjoint experiment, 5th training run, gap of 1.7% relative |
| Prediction on the 8,075 unknown chips | 53,834 polygons at confidence 0.25 |
| Confidence threshold sensitivity | merged area moves 10.6% between 0.15 and 0.40 |
| Area computed | duplicates dropped, overlaps merged, 27.143 km2 total |
| Model invariance shown | three models give 3.992, 4.025, 4.038 km2, a spread of 1.2% |
| Roof size analysis | labels median 24.4 m2, predicted 37.0 m2, 52% larger |
| Confidence against size | median confidence 0.394 for the smallest decile, 0.797 for the 7th |
| Tile coordinates decoded | filenames carry EPSG:25832 easting and northing |
| Density map | roof_density_map.png, 1,435 tiles |
| Tile ranking | tile_density.csv, coverage per 500 m tile |
| Concentration measured | half the roof area in 281 tiles, 70 km2 |
| Sampling bias found | chips over-represent built-up areas, 19.2% against 12.6% |
| Statistics on the label check | 95% confidence interval and a test for reviewer drift |
| Specific yield from PVGIS 5.3 | 998 kWh/kWp/y free-standing, 966 building-integrated, SARAH3, 2005-2023 |
| Panel power density from a datasheet | 0.2202 kWp/m2, Jinko Tiger Neo JKM440N-54HL4R-B |
| Solar potential | 5.977 GWp, 5.968 TWh/y at 100% coverage, with a 30 to 70% sensitivity range |
| Containment test on overlapping polygons | 91.7% of overlapping pairs are one polygon inside another, median ratio 1.000 |
| Visual check of predictions | 16 chips compared against their labels, misses confirmed by eye |
| Priority site list | 20 densest tiles with WGS84 coordinates, 1.90 km2 of roof from 1.4% of the land |
| Report drafted | 20 pages, all five figures placed, every number traced to this repo |

Training time across the five runs was 22.0 hours (4.70, 3.17, 4.87, 6.80, 2.50).
Billed session time is higher because it includes mounting the dataset and the
final validation pass.

### Verified on 16 November 2026

The scripts in `src/` were run on the full dataset, not only on Kaggle.

| Script | Result |
| --- | --- |
| `compute_area.py` | reproduces 27.143 km2 and every sub total exactly |
| `analyse_results.py` | reproduces the label sizes, 1,435 tiles and 45.03 km2 exactly |
| `tile_density.csv` | matches the committed copy to 8 significant figures |

A stale copy of `compute_area.py` was found and replaced. The old version had no
duplicate dropping and no merging, so it printed 30.42 km2 instead of 27.143.

One figure does not reproduce. The predicted roof sizes were originally measured
one polygon per detection. `analyse_results.py` reads the written label files,
where `buffer(0)` splits a self crossing shape into separate lines, so it counts
60,236 polygons against 53,844 detections. The extra lines are slivers: 4,491 of
them are under 1 m2 against only 164 real detections that small, and the summed
area is identical either way. The area result is unaffected because overlapping
shapes are merged. `predict_unknown.py` now drops those slivers and records how
many lines each detection became, so a future run will not have the problem.

### To do

| Task | Output | Status | By |
| --- | --- | --- | --- |
| Slides on model, method and results | about 8 slides | not started | 1 Dec |
| Send the report draft to Michalke | so the 24 hour feedback rule still applies | not started | 2 Dec, 23:59 |
| Rehearse the talk once with a timer | 15 minutes of speaking | not started | 2 Dec |
| Second reviewer on one of Judith's label rounds | agreement rate between two people | optional, drop if short of time | - |

The PVGIS and panel rows were the departed member's. They were technical
lookups, so they sat better here than with Judith. Both were done on
18 November 2026 and both are cited in the README.

## Judith: data quality, business case, sources

No coding. Runs `notebooks/label_quality_check.ipynb` and reports what she sees.

### Done

| Task | Output |
| --- | --- |
| Label quality check, 5 rounds of 40 chips | 200 chips reviewed by eye |
| Bad chips identified | 17, each with a written description of what was wrong |
| Error types recorded | 11 polygons on things that are not roofs, 6 roofs with no polygon |
| Specific non-roof objects named | a fan, a pipe, a machine, an unnamed structure |
| Business case draft | 6 sections: problem, solution, users, decisions, alternatives, limitations |

Her naming of a fan, a pipe and a machine is what connected the label errors to
the source layer being Gebaeude/Bauwerk, which covers structures and not only
buildings. That link is one of the report's main findings.

### To do

| Task | Output | Status | By |
| --- | --- | --- | --- |
| Open the Yao 2026 DOI and confirm it resolves | keep the citation or drop it | blocking, unanswered since 16 Nov | 30 Nov |
| Make the paper list and the reference list agree | five works, not six | not started | 30 Nov |
| Source for the five minute inference claim | a log line, or cut the sentence | not started | 30 Nov |
| Correct 53,834 in the business case | one number | not started | 30 Nov |
| Read her sections of the report draft | sections 3.2, 6 and 7 in her own words | not started | 1 Dec |
| Slides on the business case and data quality | about 4 slides | not started | 1 Dec |
| Confirm how many chips were checked in seeds 4 and 5 | fixes the error rate denominator | waiting since October | 30 Nov |

The papers were the departed member's. They sit better here because they feed
the business case she is already writing.

Under 5 per cent bad labels is normal. Over 15 per cent and we go back to
Stefano. The measured rate was 8.5 per cent, so the data was accepted. That rate
assumes 40 chips in each of seeds 4 and 5, which is not yet confirmed.

The photos are from March 2025 and the building outlines were updated in
August 2026. Some labels may sit on buildings that no longer exist, or miss new
ones. Only a person looking at the images can find this.

Michalke said in the lecture that he expects research papers rather than only
textbooks, so the papers count towards the grade.

## Everyone

- Writes their own section of the report.
- A contribution statement goes in the final document, including the fact that
  the group lost a member and how the work was redistributed.
- Work goes in the repository or the shared folder.

## Analysis completed beyond the brief

| Question | Answer |
| --- | --- |
| How much does the split leakage inflate the score? | 1.7% relative, measured |
| Are the chips a complete tiling of Bremen? | No, 46.3% of possible chips, 1,435 tiles |
| Does the model really miss small roofs? | Yes, median 37.0 m2 against 24.4 m2 |
| Why? | Confidence falls with size, 0.39 for the smallest decile |
| Where is the rooftop area? | Half of it in 281 tiles, 70 km2 |
| Is the sample representative? | No, biased toward built-up areas |
| Does the coverage assumption matter? | Yes, 100% against 50% halves the energy figure |
| Why do labelled polygons overlap? | Containment, not chipping: 91.7% of pairs are one shape inside another |

## Open questions

- Whether the module requires a written declaration of AI tool use, and in what
  form. Check the assignment brief before submitting.
- The page limit and required format for the report. The draft is 20 pages and
  is written to be cut rather than extended.
- Whether the large roofs in figures 3 and 4 already carry solar panels. If they
  do, the reported potential includes capacity that has already been built, and
  that belongs in the limitations.

## Decisions we made ourselves

- We report 2D footprint area, not roof surface corrected for pitch. Pitch cannot
  be measured from a photo taken straight down, so any correction factor would be
  invented. The report states this as a limitation: true roof surface is larger by
  1/cos(pitch), about 22 per cent at a 35 degree pitch, but only the south facing
  slope of a pitched roof is usable for solar, so footprint is a closer proxy for
  usable area than total roof surface would be.
- We report the figure for the area actually analysed, 27.143 km2, rather than
  scaling it to the whole city. The chips are a biased sample, so a city-wide
  number would overstate the roof fraction.
- We keep the provided split for the headline score so it stays comparable with
  other groups, and report the measured leakage alongside it rather than
  replacing the number.

## Answered

- Pixel size is 10 cm. The chips were cut from the 5000 x 5000 images with no
  resizing and incomplete edge chips were discarded. One chip is 2,621.44 m2.
  (Stefano Pinto, 30 September 2026)
- Solar suitability: assume every roof is fully suitable. Anything beyond that is
  optional. (Stefano Pinto, 30 September 2026)
- Imagery: ATKIS DOP10 Land Bremen, flown March 2025. Polygons: ALKIS
  Liegenschaftskarte Stadt Bremen, GebaeudeBauwerk.shp, updated August 2026.
