# Who does what
 
Two members. The group started with three. The third member left in October 2026
without delivering their work package, and those tasks were redistributed between
the remaining two. This is recorded here and in the contribution statement.
 
## Mamata: model, analysis, results
 
| Task | Output | Status |
| --- | --- | --- |
| Kaggle setup, GPU confirmed | 2x Tesla T4, 30 h/week quota | done |
| Dataset uploaded to Kaggle | 18.59 GB, private | done |
| Smoke test | pipeline runs end to end | done |
| Training, 4 runs | best model mask mAP50 0.666 | done |
| Leakage measurement | 1.7% relative, measured | done |
| Predict the 8,075 unknown chips | 53,834 polygons at conf 0.25 | done |
| Total roof area | 27.143 km2 across 53,830 chips | done |
| Roof size analysis | interior median 37.1 m2 vs labels 24.1 m2 | done |
| Density map and tile ranking | roof_density_map.png, tile_density.csv | done |
| Specific yield for Bremen from PVGIS | kWh per kWp per year, plus the settings used | not started |
| Panel power density | kWp per m2, from a real datasheet | not started |
| Solar potential | annual kWh | needs the two figures above |
| Second reviewer on one of Judith's label rounds | agreement rate between two people | not started |
 
The last two rows were the departed member's. PVGIS and the datasheet are
technical lookups, so they sit better here than with Judith.
 
GPU budget: 30 hours a week. Training time across the five runs was 22.0 hours
(4.70 + 3.17 + 4.87 + 6.80 + 2.50). Billed session time is higher.
Session time counts even when not training, so sessions get shut down when not
in use.
 
## Judith: data quality, business case, sources
 
No coding. Runs `notebooks/label_quality_check.ipynb` and reports what she sees.
 
| Task | Output | Status |
| --- | --- | --- |
| Label check, 5 rounds of 40 chips | 17 bad of 200, 8.5% | done |
| Business case | 1 to 2 pages | draft done, needs the numbers |
| Check the model's predictions | list of bad predictions | ready to start |
| 3 to 5 research papers | short summary of each | not started |
 
The papers were the departed member's. They sit better here because they feed
the business case she is already writing.
 
The photos are from March 2025 and the building outlines were updated in
August 2026. Some labels may sit on buildings that no longer exist, or miss new
ones. Only a person looking at the images can find this.
 
Under 5 per cent bad is normal. Over 15 per cent and we go back to Stefano. The
measured rate was 8.5 per cent, so the data was accepted.
 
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
| Does the model really miss small roofs? | Yes, interior median 37.1 m2 against 24.1 m2 |
| Why? | Confidence falls with size, 0.39 for the smallest decile |
| Where is the rooftop area? | Half of it in 281 tiles, 70 km2 |
| Is the sample representative? | No, biased toward built-up areas |
 
## Open questions
 
- Submission date. Michalke said end of November or mid December and will confirm.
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
## Answered
 
- Pixel size is 10 cm. The chips were cut from the 5000 x 5000 images with no
  resizing and incomplete edge chips were discarded. One chip is 2,621.44 m2.
  (Stefano Pinto, 30 September 2026)
- Solar suitability: assume every roof is fully suitable. Anything beyond that is
  optional. (Stefano Pinto, 30 September 2026)
- Imagery: ATKIS DOP10 Land Bremen, flown March 2025. Polygons: ALKIS
  Liegenschaftskarte Stadt Bremen, GebaeudeBauwerk.shp, updated August 2026.

