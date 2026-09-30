"""
Sanity-check the dataset before training anything.

Run this first. It confirms the folder counts match what the explanations PDF
says, checks that every image has a label, and flags malformed label lines.
Five minutes here saves a week of debugging a model that was never going to work.

Usage:
    python src/check_dataset.py --root path/to/dataset
"""

import argparse
from collections import Counter
from pathlib import Path

EXPECTED = {"train": 37681, "val": 8074, "unknown": 8075}


def check_split(root: Path, split: str, expect_labels: bool):
    img_dir = root / "images" / split
    lbl_dir = root / "labels" / split

    if not img_dir.exists():
        print(f"  MISSING: {img_dir}")
        return

    images = {p.stem for p in img_dir.glob("*.png")}
    print(f"\n{split}: {len(images)} images", end="")

    if split in EXPECTED:
        diff = len(images) - EXPECTED[split]
        print(f"  (expected {EXPECTED[split]}, difference {diff:+d})")
    else:
        print()

    if not expect_labels:
        if lbl_dir.exists():
            print(f"  note: a labels folder exists for '{split}' but none was expected")
        return

    if not lbl_dir.exists():
        print(f"  MISSING: {lbl_dir}")
        return

    labels = {p.stem for p in lbl_dir.glob("*.txt")}
    print(f"  {len(labels)} label files")

    missing = images - labels
    orphan = labels - images
    if missing:
        print(f"  WARNING: {len(missing)} images have no label file, e.g. {sorted(missing)[:3]}")
    if orphan:
        print(f"  WARNING: {len(orphan)} labels have no image, e.g. {sorted(orphan)[:3]}")

    # inspect the label contents
    empty = 0
    polygons = 0
    bad_lines = []
    classes = Counter()

    for p in lbl_dir.glob("*.txt"):
        text = p.read_text().strip()
        if not text:
            empty += 1
            continue
        for line in text.splitlines():
            parts = line.split()
            classes[parts[0]] += 1
            coords = parts[1:]
            # a polygon needs at least 3 points, and x/y must pair up
            if len(coords) < 6 or len(coords) % 2 != 0:
                bad_lines.append((p.name, line[:60]))
                continue
            values = [float(v) for v in coords]
            if min(values) < 0 or max(values) > 1:
                bad_lines.append((p.name, "coordinate outside 0-1"))
                continue
            polygons += 1

    print(f"  {polygons} polygons, {empty} empty label files "
          f"({empty / max(len(labels), 1):.1%} negatives)")
    print(f"  class ids present: {dict(classes)}")

    if bad_lines:
        print(f"  WARNING: {len(bad_lines)} malformed lines, e.g. {bad_lines[:3]}")
    else:
        print("  all label lines parse cleanly")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, help="the unzipped 'dataset' folder")
    args = parser.parse_args()

    root = Path(args.root)
    print(f"Checking {root.resolve()}")

    check_split(root, "train", expect_labels=True)
    check_split(root, "val", expect_labels=True)
    check_split(root, "unknown", expect_labels=False)

    yaml_path = root / "dataset.yaml"
    print(f"\ndataset.yaml present: {yaml_path.exists()}")
    if yaml_path.exists():
        print(yaml_path.read_text())


if __name__ == "__main__":
    main()
