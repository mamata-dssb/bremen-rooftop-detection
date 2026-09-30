# Who does what — Project 5 Rooftop Detection

Three people. One writes the code. The other two own work that is needed and
needs no programming.

---

## Mamata — technical

| # | Task | Output | Blocked by |
| --- | --- | --- | --- |
| 1 | Kaggle set up, GPU confirmed | 2× Tesla T4, 30 h/week | done |
| 2 | Upload dataset to Kaggle as private Dataset | dataset available to all three | someone downloading it |
| 3 | Run `kaggle_setup_and_smoke_test.ipynb` | proof the pipeline runs | 2 |
| 4 | Full training run | `best.pt`, mask mAP50 | 3 |
| 5 | Predict the 8,075 unknown chips | prediction label files | 4 |
| 6 | Compute total roof area | `roof_areas.csv`, total m² | 5 |
| 7 | Compute solar potential | annual kWh | 6 and C's assumptions |

Rough GPU budget: the smoke run costs minutes, the full run 12–20 hours of the
30 h weekly quota. Turn the session off when not training — idle time still burns quota.

---

## Member B — data quality

No coding. Open the notebook, press Run All, look at pictures, write down what's wrong.

| # | Task | Output | When |
| --- | --- | --- | --- |
| 1 | Run `label_quality_check.ipynb`, 3 rounds of 40 chips | list of bad chips + a bad-label rate | as soon as the data is up |
| 2 | Same on the `val` split | second rate | after 1 |
| 3 | Report the rate to the group | one number, e.g. "6 of 40" | after 2 |
| 4 | Repeat on the model's predictions | list of bad predictions | after training |
| 5 | Sanity-check predicted counts per chip | flag anything absurd | after 4 |

**Why this matters, in one line:** the aerial photos are from 2025 and the building
outlines may be from another year, so some labels will sit on buildings that no longer
exist or miss ones that do. Only a human looking at the images can catch it.

**The threshold that changes the project:** under 5% bad is normal. Over 15% and we
stop and go back to Stefano.

---

## Member C — domain and reporting

No coding. Research with sources, and the writing.

| # | Task | Output | When |
| --- | --- | --- | --- |
| 1 | Specific yield for Bremen from PVGIS | kWh per kWp per year + the PVGIS link | now |
| 2 | Panel power density (kWp per m²) | a number + a cited source | now |
| 3 | Usable roof fraction | a % + reasoning + source | now |
| 4 | Performance ratio | a number + source | now |
| 5 | Business case | 1–2 pages: who uses this, what decision it supports, what it costs | week 3 |
| 6 | 3–5 comparable studies | short summary of what others found | week 4 |
| 7 | Report and slides | the deliverables | weeks 10–11 |

**Why 1–4 matter:** the final energy number is `area × these four numbers`. The model
can be perfect and the result still worthless if these are guessed. Every one needs a
citation — PVGIS at https://re.jrc.ec.europa.eu/pvg_tools/ is the standard source for
the yield figure.

**Why 5 matters:** the module is *Digital Transformation of Organizations*. A report
that is only a model and a number misses what the course is actually assessing.

---

## Everyone

- Write your own section of the report.
- A contribution statement goes in the final document.
- Work lands in the repo or the shared folder, not in a meeting.
- If someone goes quiet for four days, the others reassign and tell Prof. Michalke —
  in October, not December.

## Still unanswered

- **Submission date.** Nobody has confirmed it. Ask Michalke this week.
- **Were the chips resized when cut from 5000×5000?** If yes, the area conversion
  constant (2621.44 m² per chip) is wrong and every result is wrong. Ask Stefano.
- **Footprint area or pitch-corrected roof surface?** Ask Stefano.
