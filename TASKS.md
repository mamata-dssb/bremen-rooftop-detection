# Who does what

Three members. One writes the code, the other two own work that needs no programming.

## Task A: Mamata, model

| Task | Output | Status |
| --- | --- | --- |
| Kaggle setup, GPU confirmed | 2x Tesla T4, 30 h/week quota | done |
| Dataset uploaded to Kaggle | 18.59 GB, private | done |
| Smoke test | pipeline runs end to end | done |
| Full training run | best.pt, mask mAP50 | not started |
| Predict the 8,075 unknown chips | prediction label files | blocked by training |
| Total roof area | roof_areas.csv | blocked by prediction |
| Solar potential | annual kWh | blocked by area and by Aziz's figures |

GPU budget: 30 hours a week. A 30-epoch run on all 37,681 chips takes roughly
6 to 12 hours. Session time counts even when not training, so the session gets
shut down when not in use.

## Task B: Judith, data quality

No coding. Runs `notebooks/label_quality_check.ipynb` and reports what she sees.

| Task | Output | Status |
| --- | --- | --- |
| Label check, 3 rounds of 40 chips | list of bad chips, and a rate | in progress |
| Same on the val split | second rate | after the first |
| Check the model's predictions | list of bad predictions | after training |
| Business case | 1 to 2 pages | not started |

The photos are from March 2025 and the building outlines were updated in
August 2026. Some labels may sit on buildings that no longer exist, or miss new
ones. Only a person looking at the images can find this.

Under 5 per cent bad is normal. Over 15 per cent and we go back to Stefano.

## Task C: Aziz, assumptions and sources

No coding. Research with citations.

| Task | Output | Status |
| --- | --- | --- |
| Specific yield for Bremen from PVGIS | kWh per kWp per year, plus the settings used | not started |
| Panel power density | kWp per m2, from a real datasheet | not started |
| 3 to 5 research papers | short summary of each | not started |
| Contact with Stefano | answers shared in the group chat | ongoing |

The final energy figure is roof area multiplied by these numbers, so they decide
the result. Each one needs a source we can cite.

Michalke said in the lecture that he expects research papers rather than only
textbooks, so the papers count towards the grade.

## Everyone

- Writes their own section of the report.
- A contribution statement goes in the final document.
- Work goes in the repository or the shared folder.

## Open questions

- Submission date. Michalke said end of November or mid December and will confirm.

## Decisions we made ourselves

- We report 2D footprint area, not roof surface corrected for pitch. Pitch cannot
  be measured from a photo taken straight down, so any correction factor would be
  invented. The report states this as a limitation: true roof surface is larger by
  1/cos(pitch), about 22 per cent at a 35 degree pitch, but only the south facing
  slope of a pitched roof is usable for solar, so footprint is a closer proxy for
  usable area than total roof surface would be.

## Answered

- Pixel size is 10 cm. The chips were cut from the 5000 x 5000 images with no
  resizing and incomplete edge chips were discarded. One chip is 2,621.44 m2.
  (Stefano Pinto, 30 September 2026)
- Solar suitability: assume every roof is fully suitable. Anything beyond that is
  optional. (Stefano Pinto, 30 September 2026)
- Imagery: ATKIS DOP10 Land Bremen, flown March 2025. Polygons: ALKIS
  Liegenschaftskarte Stadt Bremen, GebaeudeBauwerk.shp, updated August 2026.
