"""
Build a tile-disjoint train/validation split from the provided training set.

WHY THIS EXISTS
---------------
The dataset's own split was made by sampling individual chips at random:

    training_files = df["file_name"].sample(frac=0.70, random_state=42)

Chips cut from the same 5000x5000 aerial photo therefore land in different
splits. Measured on this dataset: 1,253 of 1,254 validation tiles (99.9%) also
appear in training, and every one of the 1,275 unknown tiles does.

So the provided validation score is optimistic. The model is tested on chips
from photos whose neighbouring chips it trained on - same street, same flight,
same lighting, sometimes the same building split across a chip boundary.

This script builds a clean comparison: it splits the TRAINING chips by source
tile, so no tile appears on both sides. Train a second model on this split and
the difference between the two validation scores is the size of the optimism.

Report both numbers. The provided split stays in use for the final area result,
because the unknown set is defined against it.

Usage:
    python src/make_tile_split.py --root dataset --output dataset_tilesplit
"""

import argparse
import os
import random
import re
from collections import defaultdict
from pathlib import Path

VAL_FRACTION = 0.20


def tile_of(filename: str) -> str:
    """dop10rgb_32_4670_58955_05_hb_2025_chip_35.png -> dop10rgb_32_4670_58955_05_hb_2025"""
    m = re.match(r"(.+)_chip_\d+\.(png|txt)$", filename)
    return m.group(1) if m else filename


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, help="the provided dataset folder")
    parser.add_argument("--output", required=True, help="folder for the new split")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--symlink", action="store_true",
                        help="link instead of copy (saves disk, works on Kaggle)")
    args = parser.parse_args()

    root = Path(args.root)
    out = Path(args.output)

    img_dir = root / "images" / "train"
    lbl_dir = root / "labels" / "train"

    by_tile = defaultdict(list)
    for p in img_dir.glob("*.png"):
        by_tile[tile_of(p.name)].append(p.name)

    tiles = sorted(by_tile)
    random.Random(args.seed).shuffle(tiles)

    n_val = int(len(tiles) * VAL_FRACTION)
    val_tiles = set(tiles[:n_val])
    train_tiles = set(tiles[n_val:])

    print(f"{len(tiles)} source tiles -> {len(train_tiles)} train, {len(val_tiles)} val")
    print(f"overlap between the two: {len(train_tiles & val_tiles)}  (must be 0)")

    counts = {"train": 0, "val": 0}
    for split in counts:
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    link_or_copy = os.symlink if args.symlink else None
    if link_or_copy is None:
        import shutil
        link_or_copy = shutil.copyfile

    for tile, names in by_tile.items():
        split = "val" if tile in val_tiles else "train"
        for name in names:
            stem = name[:-4]
            for src, dst in [
                (img_dir / name, out / "images" / split / name),
                (lbl_dir / f"{stem}.txt", out / "labels" / split / f"{stem}.txt"),
            ]:
                if src.exists() and not dst.exists():
                    link_or_copy(src.resolve(), dst)
            counts[split] += 1

    print(f"chips: {counts}")

    (out / "data.yaml").write_text(
        f"path: {out.resolve()}\n"
        "train: images/train\n"
        "val: images/val\n\n"
        "names:\n"
        "  0: roof\n"
    )
    print(f"\nwrote {out / 'data.yaml'}")
    print("\nNow train on this and compare its val mAP50 against the run on the "
          "provided split. The gap is what chip-level splitting hides.")


if __name__ == "__main__":
    main()
