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

DOUBLE COUNTING
---------------
Two things can make a naive sum too large, and this script handles both.

1. Exact duplicates. 577 of the 8,074 validation label files contain the same
   polygon written twice. Ultralytics reported this during the training run of
   1 October 2026 ("duplicate labels removed"). Identical coordinate lines
   inside one chip are dropped here before anything is measured.

2. Overlapping polygons. Two different buildings whose outlines overlap would
   have their shared strip counted twice. The script therefore reports a merged
   total as well: all polygons in a chip are merged into one shape first, and
   that shape's area is measured. The merged total is the figure to quote.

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
from shapely.ops import unary_union

PIXELS_PER_CHIP = 512
METRES_PER_PIXEL = 0.10
CHIP_AREA_M2 = (PIXELS_PER_CHIP * METRES_PER_PIXEL) ** 2   # 2621.44


def parse_label_file(path: Path):
    """
    Read one YOLO segmentation label file.

    Returns (polygons, n_duplicates_dropped).
    A duplicate is a coordinate line that already appeared in the same file.
    """
    text = path.read_text().strip()
    if not text:
        return [], 0

    polygons = []
    seen = set()
    duplicates = 0

    for line_no, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if len(parts) < 7:          # class id + at least 3 points
            continue

        key = " ".join(parts)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)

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

        polygons.append(poly)

    return polygons, duplicates


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", nargs="+", required=True,
                        help="one or more folders of YOLO label files")
    parser.add_argument("--output", default="results/roof_areas.csv")
    args = parser.parse_args()

    rows = []
    merged_by_source = {}     # source -> merged area in m2
    dupes_by_source = {}      # source -> duplicate lines dropped

    for folder in args.labels:
        folder = Path(folder)
        source = folder.name
        files = sorted(folder.glob("*.txt"))
        print(f"{source}: {len(files)} label files")

        merged_by_source.setdefault(source, 0.0)
        dupes_by_source.setdefault(source, 0)

        for f in files:
            polygons, duplicates = parse_label_file(f)
            dupes_by_source[source] += duplicates

            for i, poly in enumerate(polygons):
                rows.append({
                    "source": source,
                    "chip": f.stem,
                    "polygon_index": i,
                    "area_normalised": poly.area,
                    "area_m2": poly.area * CHIP_AREA_M2,
                })

            if polygons:
                merged = unary_union(polygons)
                merged_by_source[source] += merged.area * CHIP_AREA_M2

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    with out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["source", "chip", "polygon_index",
                                                "area_normalised", "area_m2"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n{len(rows)} polygons written to {out}")

    by_source = {}
    for r in rows:
        by_source.setdefault(r["source"], []).append(r["area_m2"])

    print(f"\n{'source':<12} {'polygons':>10} {'dup dropped':>12} "
          f"{'summed m2':>16} {'merged m2':>16} {'mean m2':>10}")

    grand_sum = 0.0
    grand_merged = 0.0
    for source, areas in by_source.items():
        total = sum(areas)
        merged = merged_by_source[source]
        grand_sum += total
        grand_merged += merged
        print(f"{source:<12} {len(areas):>10,} {dupes_by_source[source]:>12,} "
              f"{total:>16,.0f} {merged:>16,.0f} {total/len(areas):>10,.1f}")

    print(f"{'TOTAL':<12} {len(rows):>10,} {sum(dupes_by_source.values()):>12,} "
          f"{grand_sum:>16,.0f} {grand_merged:>16,.0f}")

    print(f"\nSummed (overlaps counted twice):  {grand_sum/1e6:,.3f} km2")
    print(f"Merged (overlaps counted once):   {grand_merged/1e6:,.3f} km2  <- quote this one")

    overlap = grand_sum - grand_merged
    if grand_sum > 0:
        print(f"Difference from overlap:          {overlap/1e6:,.3f} km2 "
              f"({overlap/grand_sum:.2%})")

    # a mean roof far outside roughly 40-400 m2 means the conversion is wrong
    mean_all = grand_sum / max(len(rows), 1)
    if not 20 <= mean_all <= 800:
        print(f"\nWARNING: mean roof area is {mean_all:,.0f} m2, which is not plausible.")
        print("Check the 10 cm per pixel assumption before using these numbers.")


if __name__ == "__main__":
    main()
