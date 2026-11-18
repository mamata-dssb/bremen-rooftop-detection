"""
Analyse the finished predictions: roof sizes, and where the rooftop area is.

Reads the real labels and the predicted label files, and produces three things:

    1. Roof size statistics, split by whether a polygon touches a chip edge.
    2. tile_density.csv, roof coverage per 500 m orthophoto tile.
    3. roof_density_map.png, that coverage plotted in map coordinates.

WHY THE EDGE SPLIT MATTERS
--------------------------
54% of polygons touch a chip boundary, so they are fragments of buildings cut by
the tiling rather than buildings. Measured on this dataset, edge cutting barely
moves the median (labels 24.1 m2 interior against 24.7 m2 edge) but more than
doubles the mean (43.3 against 97.5), because large buildings are the ones most
likely to cross a boundary. Medians on interior polygons are therefore the
comparison to quote.

TILE COORDINATES
----------------
Chip filenames carry their position:

    dop10rgb_32_4955_58875_05_hb_2025_chip_11
                ^^^^ ^^^^^
                     easting 495,500 m, northing 5,887,500 m, EPSG:25832

Confirmed by the 500 m spacing between consecutive tiles, which matches the
5000 px tile at 10 cm per pixel.

Usage:
    python src/analyse_results.py \
        --labels dataset/labels/train dataset/labels/val \
        --predictions predictions/unknown \
        --outdir results
"""

import argparse
import csv
import re
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

CHIP_AREA_M2 = (512 * 0.10) ** 2   # 2621.44
TILE_M2 = 500 * 500
EDGE_EPS = 0.005                   # about 2.5 px of 512


def touches_edge(poly) -> bool:
    x0, y0, x1, y1 = poly.bounds
    return x0 <= EDGE_EPS or y0 <= EDGE_EPS or x1 >= 1 - EDGE_EPS or y1 >= 1 - EDGE_EPS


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


def collect(folders):
    """chip stem -> merged area in m2, plus interior and edge polygon areas."""
    chip_area = {}
    interior, edge = [], []

    for folder in folders:
        for path in sorted(Path(folder).glob("*.txt")):
            polys = read_label(path)
            if polys:
                chip_area[path.stem] = unary_union(polys).area * CHIP_AREA_M2
                for poly in polys:
                    target = edge if touches_edge(poly) else interior
                    target.append(poly.area * CHIP_AREA_M2)
            else:
                chip_area[path.stem] = 0.0

    return chip_area, interior, edge


def describe(name, areas):
    a = np.array(areas)
    print(f"{name:<26}{len(a):>10,}{a.mean():>9.1f}{np.median(a):>9.1f}"
          f"{np.percentile(a, 95):>9.1f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", nargs="+", required=True,
                        help="folders of real label files")
    parser.add_argument("--predictions", required=True,
                        help="folder of predicted label files")
    parser.add_argument("--outdir", default="results")
    parser.add_argument("--min-chips", type=int, default=10,
                        help="tiles with fewer sampled chips are left off the map")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    lab_area, lab_int, lab_edge = collect(args.labels)
    pred_area, pred_int, pred_edge = collect([args.predictions])

    print(f"{'group':<26}{'n':>10}{'mean':>9}{'median':>9}{'p95':>9}")
    describe("labels, interior", lab_int)
    describe("labels, touching edge", lab_edge)
    describe("predicted, interior", pred_int)
    describe("predicted, touching edge", pred_edge)

    li, pi = np.median(lab_int), np.median(pred_int)
    print(f"\ninterior only: labels {li:.1f} m2 against predicted {pi:.1f} m2 "
          f"({(pi - li) / li:+.1%})")

    chip_area = {**lab_area, **pred_area}
    print(f"chips with an area recorded: {len(chip_area):,}")

    tile_roof, tile_chips = {}, {}
    for chip, area in chip_area.items():
        m = re.match(r"dop10rgb_32_(\d+)_(\d+)_", chip)
        if not m:
            continue
        key = (int(m.group(1)) * 100, int(m.group(2)) * 100)
        tile_roof[key] = tile_roof.get(key, 0.0) + area
        tile_chips[key] = tile_chips.get(key, 0) + 1

    rows = [(e, n, tile_chips[(e, n)], roof,
             roof / (tile_chips[(e, n)] * CHIP_AREA_M2))
            for (e, n), roof in tile_roof.items()]
    rows.sort(key=lambda r: -r[4])

    csv_path = outdir / "tile_density.csv"
    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["easting_m", "northing_m", "chips", "roof_m2", "roof_fraction"])
        w.writerows(rows)
    print(f"\n{len(rows):,} tiles written to {csv_path}")

    frac = np.array([r[4] for r in rows])
    est = frac * TILE_M2
    order = np.argsort(-est)
    cum = np.cumsum(est[order]) / est.sum()

    print(f"\nestimated roof across the tiled area: {est.sum() / 1e6:.2f} km2")
    print(f"tiles with no roof found: {(frac == 0).sum():,}")

    print(f"\n{'densest share of tiles':>24}{'share of roof area':>22}")
    for p in [0.05, 0.10, 0.25, 0.50]:
        k = int(len(order) * p)
        print(f"{p:>23.0%}{cum[k - 1]:>22.1%}")

    plot(rows, args.min_chips, outdir / "roof_density_map.png")


def plot(rows, min_chips, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    east = np.array([r[0] for r in rows]) / 1000
    north = np.array([r[1] for r in rows]) / 1000
    frac = np.array([r[4] for r in rows]) * 100
    keep = np.array([r[2] for r in rows]) >= min_chips

    vmax = float(np.percentile(frac[keep], 98))

    fig, ax = plt.subplots(figsize=(8.5, 8.5), facecolor="white")
    sc = ax.scatter(east[keep], north[keep], c=frac[keep], s=16, marker="s",
                    cmap="Blues", vmin=0, vmax=vmax, linewidths=0)

    ax.set_facecolor("#f7f7f7")
    ax.set_xlabel("UTM 32N easting (km)")
    ax.set_ylabel("UTM 32N northing (km)")
    ax.set_title("Rooftop coverage by 500 m tile", pad=12)
    ax.set_aspect("equal")
    ax.grid(True, linewidth=0.3, alpha=0.3)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_linewidth(0.5)
        spine.set_alpha(0.4)

    cb = fig.colorbar(sc, ax=ax, shrink=0.65, pad=0.02)
    cb.set_label(f"roof area as % of tile area (scale capped at {vmax:.0f}%)")
    cb.outline.set_linewidth(0.5)

    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    print(f"map written to {path}")

    print(f"\ntiles shown     {keep.sum():,} with {min_chips} or more chips")
    print(f"median coverage {np.median(frac[keep]):.1f}%")
    print(f"90th percentile {np.percentile(frac[keep], 90):.1f}%")


if __name__ == "__main__":
    main()
