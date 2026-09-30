"""
Convert YOLO segmentation polygons into real rooftop area in square metres.

THE CONVERSION
--------------
Each chip is 512 x 512 pixels, cut from an orthophoto at 10 cm per pixel.

    chip side  = 512 px x 0.1 m/px = 51.2 m
    chip area  = 51.2 m x 51.2 m   = 2621.44 m2

Polygon coordinates in the label files are normalised to 0-1 of the chip, so a
polygon's area in normalised units multiplies straight through:

    area_m2 = normalised_polygon_area x 2621.44

CONFIRMED by the project owner (Stefano Pinto, 30 Sept 2026): the 5000x5000
orthophotos were chipped directly into 512x512 pieces with no resizing, and
incomplete edge chips were discarded. 1 pixel = 10 cm. So 2621.44 m2 per chip
is correct.

This gives the 2D building FOOTPRINT area. Real roof surface is larger, because
the roofs in these images are pitched. We report footprint and state this as a
limitation rather than guessing a pitch angle we cannot measure from a
straight-down photo.

Note: interior courtyards are not excluded. The label file only carries each
building's exterior ring (the project owner's code discards interior holes), so
buildings built around a courtyard are counted as solid. This slightly
overestimates area and belongs in the limitations section.

Usage:
    python src/compute_area.py \
        --labels dataset/labels/train dataset/labels/val predictions/unknown \
        --output results/roof_areas.csv
"""

import argparse
import csv
from pathlib import Path

from shapely.geometry import Polygon

PIXELS_PER_CHIP = 512
METRES_PER_PIXEL = 0.10
CHIP_AREA_M2 = (PIXELS_PER_CHIP * METRES_PER_PIXEL) ** 2   # 2621.44


def parse_label_file(path: Path):
    """Yield shapely Polygons from one YOLO segmentation label file."""
    text = path.read_text().strip()
    if not text:
        return

    for line_no, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if len(parts) < 7:          # class id + at least 3 points
            continue

        values = [float(v) for v in parts[1:]]
        if len(values) % 2 != 0:
            print(f"  skipping malformed line {line_no} in {path.name}")
            continue

        points = list(zip(values[0::2], values[1::2]))
        poly = Polygon(points)

        if not poly.is_valid:
            poly = poly.buffer(0)   # standard fix for self-intersecting polygons
        if poly.is_empty or poly.area <= 0:
            continue

        yield poly


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", nargs="+", required=True,
                        help="one or more folders of YOLO label files")
    parser.add_argument("--output", default="results/roof_areas.csv")
    args = parser.parse_args()

    rows = []

    for folder in args.labels:
        folder = Path(folder)
        source = folder.name
        files = sorted(folder.glob("*.txt"))
        print(f"{source}: {len(files)} label files")

        for f in files:
            for i, poly in enumerate(parse_label_file(f)):
                rows.append({
                    "source": source,
                    "chip": f.stem,
                    "polygon_index": i,
                    "area_normalised": poly.area,
                    "area_m2": poly.area * CHIP_AREA_M2,
                })

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    with out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["source", "chip", "polygon_index",
                                                "area_normalised", "area_m2"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n{len(rows)} polygons written to {out}")

    # summary per source, plus a sanity check
    by_source = {}
    for r in rows:
        by_source.setdefault(r["source"], []).append(r["area_m2"])

    print(f"\n{'source':<12} {'polygons':>10} {'total m2':>16} {'mean m2':>10}")
    grand_total = 0.0
    for source, areas in by_source.items():
        total = sum(areas)
        grand_total += total
        print(f"{source:<12} {len(areas):>10,} {total:>16,.0f} {total/len(areas):>10,.1f}")

    print(f"{'TOTAL':<12} {len(rows):>10,} {grand_total:>16,.0f}")
    print(f"\n= {grand_total/1e6:,.2f} km2 of rooftop")

    # a mean roof far outside roughly 40-400 m2 means the conversion is wrong
    mean_all = grand_total / max(len(rows), 1)
    if not 20 <= mean_all <= 800:
        print(f"\nWARNING: mean roof area is {mean_all:,.0f} m2, which is not plausible.")
        print("Check the 10 cm per pixel assumption before using these numbers.")


if __name__ == "__main__":
    main()
