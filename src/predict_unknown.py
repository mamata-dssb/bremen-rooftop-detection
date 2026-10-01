"""
Run the trained model on the 'unknown' images and write predicted polygons
in the same YOLO segmentation format as the provided labels.

Writing predictions in the SAME format as the ground truth means the area
calculation downstream treats both identically, with no special cases.

Usage:
    python src/predict_unknown.py \
        --weights runs/segment/rooftop-full/weights/best.pt \
        --images  dataset/images/unknown \
        --output  predictions/unknown
"""

import argparse
from pathlib import Path

from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--images", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--conf", type=float, default=0.25,
                        help="confidence threshold - report how this was chosen")
    parser.add_argument("--imgsz", type=int, default=512)
    parser.add_argument("--batch", type=int, default=16)
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    model = YOLO(args.weights)

    images = sorted(Path(args.images).glob("*.png"))
    print(f"{len(images)} images to predict")

    written = 0
    empty = 0
    total_polygons = 0

    # stream=True so results are not all held in memory at once
    results = model.predict(
        source=[str(p) for p in images],
        conf=args.conf,
        imgsz=args.imgsz,
        stream=True,
        verbose=False,
    )

    for img_path, result in zip(images, results):
        lines = []

        if result.masks is not None:
            # xyn = polygon points already normalised to 0-1
            for polygon in result.masks.xyn:
                if len(polygon) < 3:
                    continue
                coords = " ".join(f"{x:.6f} {y:.6f}" for x, y in polygon)
                lines.append(f"0 {coords}")

        (out_dir / f"{img_path.stem}.txt").write_text("\n".join(lines))

        total_polygons += len(lines)
        if lines:
            written += 1
        else:
            empty += 1

    print(f"\n{written} images with predictions, {empty} with none")
    print(f"{total_polygons} predicted polygons total")
    print(f"written to {out_dir}")


if __name__ == "__main__":
    main()
