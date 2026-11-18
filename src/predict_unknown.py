"""
Run the trained model on the 'unknown' images.

Writes two things:

    predictions/unknown/*.txt   one file per chip, same YOLO segmentation format
                                as the provided labels, so compute_area.py treats
                                predicted and real polygons identically.

    detections.csv              every detection down to confidence 0.05, with its
                                confidence, area and the number of lines it was
                                written as. This is what makes the threshold
                                sensitivity analysis possible without predicting
                                again.

BATCHING IS NOT OPTIONAL
------------------------
Ultralytics treats a list passed as `source` as a single batch and loads all of
it onto the GPU at once. Handing it all 8,075 chips asks for about 24 GB and
fails on a 16 GB card. `stream=True` streams the results, not the loading, so it
does not help. The images are therefore fed in chunks of --batch.

ONE DETECTION CAN NEED MORE THAN ONE LINE
-----------------------------------------
A predicted outline sometimes crosses itself. `buffer(0)` is the standard repair
and it can split such a shape into several pieces. A YOLO label line holds one
ring, so a split detection has to be written as several lines, and the written
file then holds more polygons than the model actually found.

Most of those extra pieces are not roofs. In the run of 4 November 2026 the
files held 60,236 lines for 53,844 detections, and 4,491 of those lines were
under 1 m2 against only 164 real detections that small. The rest were slivers
left behind by the repair, and counting them as roofs pulls the predicted median
roof size down by about a third.

Pieces smaller than MIN_PIECE_SHARE of their own detection are therefore
dropped, and the `pieces` column records how many lines each detection became,
so the grouping can be recovered from the csv. Area is unaffected either way,
because compute_area.py merges overlapping shapes within a chip before
measuring.

THE CONFIDENCE FLOOR
--------------------
Prediction runs at --floor-conf 0.05 and the label files are written at
--conf 0.25. Measured on this dataset, the merged area moves 10.6% between
thresholds of 0.15 and 0.40, so the choice has to be reported rather than
assumed. Keeping every detection above 0.05 in detections.csv means the
threshold can be changed later without a second GPU run.

Usage:
    python src/predict_unknown.py \
        --weights runs/segment/rooftop-s30/weights/best.pt \
        --images  dataset/images/unknown \
        --output  predictions/unknown \
        --csv     results/detections.csv
"""

import argparse
import csv
import time
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon
from ultralytics import YOLO

CHIP_AREA_M2 = (512 * 0.10) ** 2   # 2621.44
MIN_PIECE_SHARE = 0.01


def pieces(geom):
    """The parts of one detection worth writing, slivers from buffer(0) dropped."""
    if isinstance(geom, Polygon):
        parts = [geom]
    elif isinstance(geom, MultiPolygon):
        parts = list(geom.geoms)
    else:
        parts = [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]

    parts = [p for p in parts if not p.is_empty and p.area > 0]
    if not parts:
        return []

    total = sum(p.area for p in parts)
    kept = [p for p in parts if p.area >= total * MIN_PIECE_SHARE]
    return kept or [max(parts, key=lambda p: p.area)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--images", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--csv", default="results/detections.csv")
    parser.add_argument("--conf", type=float, default=0.25,
                        help="threshold for the written label files")
    parser.add_argument("--floor-conf", type=float, default=0.05,
                        help="keep everything above this in the csv")
    parser.add_argument("--imgsz", type=int, default=512,
                        help="must match the imgsz the model was trained at")
    parser.add_argument("--batch", type=int, default=64,
                        help="images per GPU batch; lower this if memory runs out")
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    images = sorted(Path(args.images).glob("*.png"))
    print(f"{len(images):,} images to predict")

    model = YOLO(args.weights)

    per_chip = {}
    skipped = 0
    split = 0
    t0 = time.time()

    for start in range(0, len(images), args.batch):
        chunk = images[start:start + args.batch]

        results = model.predict(
            source=[str(p) for p in chunk],
            conf=args.floor_conf,
            imgsz=args.imgsz,
            verbose=False,
        )

        for img_path, result in zip(chunk, results):
            found = []
            if result.masks is not None:
                confs = result.boxes.conf.tolist()
                for polygon, conf in zip(result.masks.xyn, confs):
                    if len(polygon) < 3:
                        skipped += 1
                        continue
                    poly = Polygon([(float(x), float(y)) for x, y in polygon])
                    if not poly.is_valid:
                        poly = poly.buffer(0)
                    parts = pieces(poly)
                    if not parts:
                        skipped += 1
                        continue
                    if len(parts) > 1:
                        split += 1
                    found.append((parts, float(conf)))
            per_chip[img_path.stem] = found

        del results
        done = start + len(chunk)
        if (start // args.batch) % 15 == 0 or done == len(images):
            print(f"{done:>7,} / {len(images):,}   {done / (time.time() - t0):.0f} chips/s",
                  flush=True)

    n_det = sum(len(v) for v in per_chip.values())
    print(f"\n{n_det:,} detections at confidence >= {args.floor_conf}")
    print(f"{skipped:,} skipped as degenerate shapes")
    print(f"{split:,} needed more than one line after buffer(0) split them")

    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chip", "polygon_index", "confidence", "area_normalised",
                    "area_m2", "pieces"])
        for chip, dets in per_chip.items():
            for j, (parts, conf) in enumerate(dets):
                area = sum(p.area for p in parts)
                w.writerow([chip, j, f"{conf:.4f}", f"{area:.8f}",
                            f"{area * CHIP_AREA_M2:.3f}", len(parts)])
    print(f"written to {csv_path}")

    written = 0
    lines_total = 0
    for chip, dets in per_chip.items():
        lines = []
        for parts, conf in dets:
            if conf < args.conf:
                continue
            for p in parts:
                coords = " ".join(f"{x:.6f} {y:.6f}" for x, y in p.exterior.coords)
                lines.append(f"0 {coords}")
        (out_dir / f"{chip}.txt").write_text("\n".join(lines))
        lines_total += len(lines)
        if lines:
            written += 1

    print(f"\n{len(per_chip):,} label files written to {out_dir}")
    print(f"{written:,} contain at least one roof at confidence >= {args.conf}")
    print(f"{lines_total:,} polygon lines in total")


if __name__ == "__main__":
    main()
