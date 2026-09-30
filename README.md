# Rooftop Detection — Bremen Solar Potential

Project 5, MDSSB-DSAI-01 Digital Transformation of Organizations, Fall 2026.

Instance segmentation of rooftops on Bremen orthophotos, used to estimate total
roof area and annual solar energy potential.

## The data (provided by Stefano Pinto, 21 Sept 2026)

Already chipped and labelled — no tiling or polygon conversion needed.

| Folder | Files | Labels |
| --- | --- | --- |
| `images/train` | 37,681 | yes |
| `images/val` | 8,074 | yes |
| `images/unknown` | 8,075 | **no — this is what we predict** |

- Chips are **512 × 512 px**, cut from 5000 × 5000 orthophotos at 10 cm/pixel
- Labels are YOLO segmentation format, one class: `0` = roof
- Empty label files exist where a chip has no roof (~10% of training, kept as negatives)
- Unzipped size: **17.4 GB**
- `dataset/dataset.yaml` is included

## Pipeline

```
check_dataset.py     verify counts, labels, coordinate ranges
      ↓
train.py             YOLO-seg, imgsz=512, on Kaggle GPU
      ↓
predict_unknown.py   predict polygons for the 8,075 unlabelled chips
      ↓
compute_area.py      all polygons (train + val + predicted) → m²
      ↓
solar_potential.py   area → capacity → annual kWh
```

## Running it

```bash
pip install -r requirements.txt

# 1. always start here
python src/check_dataset.py --root dataset

# 2. quick smoke run before committing GPU hours
python src/train.py --data dataset/dataset.yaml --epochs 3 --fraction 0.05

# 3. real run
python src/train.py --data dataset/dataset.yaml --epochs 50

# 4. predict the unknown chips
python src/predict_unknown.py \
    --weights runs/segment/rooftop-seg/weights/best.pt \
    --images dataset/images/unknown \
    --output predictions/unknown

# 5. total area
python src/compute_area.py \
    --labels dataset/labels/train dataset/labels/val predictions/unknown \
    --output results/roof_areas.csv

# 6. solar potential (fill in the PVGIS figure first)
python src/solar_potential.py --areas results/roof_areas.csv
```

## The area conversion

```
chip side = 512 px × 0.1 m/px = 51.2 m
chip area = 51.2² = 2621.44 m²
area_m2   = normalised polygon area × 2621.44
```

Checked against a real polygon from Stefano's example file (`chip_65`): 42.9 m²,
which is a plausible small roof.

**This assumes the chips were cut at native 10 cm resolution and not resized.**
Confirm with Stefano. If they were resized, every number in the report is wrong.

## Open questions for Stefano

1. Were the chips resized when cut, or are they still 10 cm per pixel?
2. Footprint area, or roof surface corrected for pitch?
3. Own solar assumptions (kWp/m², performance ratio, yield), or a reference?
4. Deliverables besides the repo — report, and what length?

## Things that will break this project

- **`imgsz` must be 512.** The YOLO default of 640 silently upscales every chip.
- **Only `train` and `val` exist.** `val` is used for early stopping, so it isn't a
  clean test set. Either report that honestly or carve a held-out slice off `train`.
- **17.4 GB.** Don't move this around repeatedly. Upload to Kaggle once as a Dataset
  and work there. Stefano offered to cut it down to central Bremen if it's too heavy.
- **The solar numbers are assumptions, not results.** Every constant in
  `solar_potential.py` needs a sourced value and a citation.

## Status

| Step | Owner | Status |
| --- | --- | --- |
| Data downloaded and unzipped | | in progress |
| Dataset check | | code ready |
| Training | | code ready, not run |
| Prediction on unknown | | code ready, not run |
| Area calculation | | code ready, conversion verified |
| Solar potential | | blocked on PVGIS figure |
| Report | | not started |
