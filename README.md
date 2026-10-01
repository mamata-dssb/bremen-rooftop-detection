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
| polygons | 286,998 | 61,718 |
| malformed lines | 0 | 0 |
| coordinates outside 0 to 1 | 0 | 0 |
| empty (negative) chips | 4,057 (10.8%) | 815 (10.1%) |
| polygons touching a chip edge | 54.3% | 54.7% |

Total labelled footprint area: **25.675 km²**.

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

`make_tile_split.py` is not part of this chain. See Known issues.

## Running it

```bash
pip install -r requirements.txt

python src/check_dataset.py --root dataset

# smoke run first, before spending GPU quota
python src/train.py --data dataset/dataset.yaml --epochs 2 --fraction 0.02

python src/train.py --data dataset/dataset.yaml --epochs 30

python src/predict_unknown.py \
    --weights runs/segment/rooftop-full/weights/best.pt \
    --images dataset/images/unknown \
    --output predictions/unknown

python src/compute_area.py \
    --labels dataset/labels/train dataset/labels/val predictions/unknown \
    --output results/roof_areas.csv

python src/solar_potential.py --areas results/roof_areas.csv
```

## Area conversion

```
chip side = 512 px × 0.1 m/px = 51.2 m
chip area = 51.2² = 2,621.44 m²
area_m²   = normalised polygon area × 2,621.44
```

## Known issues

**The provided split leaks.** Train, validation and unknown were sampled at the
individual chip level, so chips from the same aerial photo appear in more than
one split. Measured: 1,253 of 1,254 validation tiles (99.9%) also appear in
training, and all 1,275 unknown tiles do. The provided validation score is
therefore optimistic. `make_tile_split.py` builds a tile-disjoint split from the
training chips so the size of that optimism can be measured and reported.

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
some labels may not match what is visible. The label quality check quantifies
this.

## Notebooks

- `kaggle_setup_and_smoke_test.ipynb`: GPU check, dataset check, 2-epoch smoke
  run, area conversion sanity check
- `train_full.ipynb`: the real run. 30 epochs, all 37,681 chips, both T4s
- `label_quality_check.ipynb`: no coding required; displays chips with their
  polygons overlaid so mismatches can be counted by eye

## Things that will break this

- **`imgsz` must be 512.** The YOLO default of 640 silently upscales every chip.
- **`/kaggle/input` is read-only** and ultralytics writes a `labels.cache` next
  to the labels. Copy the labels into `/kaggle/working` and symlink the images,
  otherwise every run rescans 45,755 label files.
- **The solar constants are unset on purpose.** `solar_potential.py` refuses to
  run until real, cited values are entered.
