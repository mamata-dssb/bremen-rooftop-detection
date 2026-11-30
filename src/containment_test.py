"""
Establish why labelled polygons overlap each other.

THE QUESTION
------------
Labelled polygons overlap by 8.4% of their area in train and 8.6% in val. ALKIS
building footprints should not overlap at all, so something in the source layer
is producing them. Two explanations fit:

    containment     a small structure recorded on top of a larger building, so
                    one polygon lies inside the other. This would mean the
                    source layer Gebaeude/Bauwerk is recording roof plant as
                    its own structure, which is what the label review found by
                    eye when it identified a fan, a pipe and a machine.

    edge artefact   two polygons clipping at a boundary, which would point to
                    the chipping rather than the source data.

The two are distinguishable. For each overlapping pair, divide the area of the
intersection by the area of the SMALLER polygon. Containment gives a value near
1 because the smaller shape is almost entirely inside the larger. An edge
artefact gives a small value because only a sliver is shared.

MEASURED RESULT (6,000 random training chips, seed 42)
------------------------------------------------------
    7,255 overlapping pairs, median ratio 1.000

    >= 0.99  contained        6,652   91.7%
    0.90 to 0.99                 17    0.2%
    0.50 to 0.90                 44    0.6%
    0.10 to 0.50                 37    0.5%
    <  0.10  edge contact       505    7.0%

    inner polygon of a contained pair   median 11.2 m2
    outer polygon                       median 99.9 m2
    all labelled polygons               median 24.5 m2
    inner as a share of its outer       median 0.125
    inner polygons under 10 m2          47%

Containment, not chipping. The inner polygon is half the size of a typical
label and the outer is four times it, which is small structures sitting on
large buildings. The overlap and the label errors therefore have one cause.

This makes merging before measuring the correct treatment rather than merely a
convenient one: the overlapping area is real roof counted twice, not two
separate roofs. See compute_area.py.

Usage:
    python src/containment_test.py --labels dataset/labels/train
    python src/containment_test.py --labels dataset/labels/train --sample 0
"""

import argparse
import random
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

CHIP_AREA_M2 = (512 * 0.10) ** 2   # 2621.44
CONTAINED = 0.99


def read_label(path: Path):
    """Polygons from one YOLO segmentation file, exact duplicate lines dropped."""
    text = path.read_text().strip()
    if not text:
        return []

    seen, polys = set(), []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 7:
            continue
        key = " ".join(parts)
        if key in seen:
            continue
        seen.add(key)

        values = [float(v) for v in parts[1:]]
        if len(values) % 2:
            continue
        poly = Polygon(list(zip(values[0::2], values[1::2])))
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.area <= 0:
            continue
        polys.append(poly)
    return polys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", required=True, help="folder of label files")
    parser.add_argument("--sample", type=int, default=6000,
                        help="chips to examine; 0 means all of them")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    files = sorted(Path(args.labels).glob("*.txt"))
    if args.sample:
        random.seed(args.seed)
        random.shuffle(files)
        files = files[:args.sample]

    ratios, inner, outer, every = [], [], [], []

    for path in files:
        polys = read_label(path)
        every += [p.area * CHIP_AREA_M2 for p in polys]
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                a, b = polys[i], polys[j]
                if not a.intersects(b):
                    continue
                shared = a.intersection(b).area
                if shared <= 0:
                    continue
                small, large = (a, b) if a.area < b.area else (b, a)
                ratio = shared / small.area
                ratios.append(ratio)
                if ratio >= CONTAINED:
                    inner.append(small.area * CHIP_AREA_M2)
                    outer.append(large.area * CHIP_AREA_M2)

    r = np.array(ratios)
    print(f"chips examined     {len(files):,}")
    print(f"overlapping pairs  {len(r):,}")
    print(f"median ratio       {np.median(r):.3f}")

    print(f"\n{'intersection over smaller polygon':<36}{'pairs':>9}{'share':>9}")
    bands = [(CONTAINED, 1.01, ">= 0.99  contained"), (0.90, CONTAINED, "0.90 to 0.99"),
             (0.50, 0.90, "0.50 to 0.90"), (0.10, 0.50, "0.10 to 0.50"),
             (0.0, 0.10, "<  0.10  edge contact")]
    for lo, hi, label in bands:
        n = int(((r >= lo) & (r < hi)).sum())
        print(f"  {label:<34}{n:>9,}{n / len(r):>9.1%}")

    i_arr, o_arr, e_arr = np.array(inner), np.array(outer), np.array(every)
    print(f"\n{'group':<34}{'n':>9}{'median m2':>12}")
    print(f"  {'all labelled polygons':<32}{len(e_arr):>9,}{np.median(e_arr):>12.1f}")
    print(f"  {'contained (inner) polygon':<32}{len(i_arr):>9,}{np.median(i_arr):>12.1f}")
    print(f"  {'containing (outer) polygon':<32}{len(o_arr):>9,}{np.median(o_arr):>12.1f}")
    print(f"\ninner as a share of its outer, median {np.median(i_arr / o_arr):.3f}")
    print(f"inner polygons under 10 m2            {(i_arr < 10).mean():.1%}")

    share = ((r >= CONTAINED).sum()) / len(r)
    print(f"\n{share:.1%} of overlapping pairs are one polygon inside another.")
    print("Edge artefacts from the chipping would show as low ratios instead.")


if __name__ == "__main__":
    main()
