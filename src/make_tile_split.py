"""
Measure how much the provided split's tile leakage inflates the score.

WHY THIS EXISTS
---------------
The dataset's own split was made by sampling individual chips at random:

    training_files = df["file_name"].sample(frac=0.70, random_state=42)

Chips cut from the same 5000x5000 aerial photo therefore land in different
splits. Measured on this dataset: 1,253 of 1,254 validation tiles (99.9%) also
appear in training, and every one of the 1,275 unknown tiles does.

So a validation score on the provided split is optimistic. The question is by
how much, and that cannot be answered by inspection.

THE EXPERIMENT
--------------
This script builds three sets out of the training chips alone:

    train         chips from 85% of the tiles, 85% of each of those tiles' chips
    val_leaked    the remaining 15% of chips from those SAME tiles
    val_disjoint  every chip from the other 15% of tiles

One model is then trained on `train` and validated on both. Same model, same
training, same amount of data. The only difference between the two validation
sets is whether the model has seen other chips from that tile. The gap between
the two scores is the leakage, measured rather than guessed.

MEASURED RESULT (yolo11s-seg, 20 epochs, 512 px, 1,434 tiles)
-------------------------------------------------------------
    chips from seen tiles      mask mAP50 0.6408   mAP50-95 0.4226
    chips from unseen tiles    mask mAP50 0.6301   mAP50-95 0.4168
    gap                                  +0.0107           +0.0058
    relative                               +1.7%             +1.4%

The leakage is small. Sharing a tile means sharing the flight, the season and
the lighting, but a 512 px chip is a small piece of a 5000 px photo, so
neighbouring chips mostly contain different buildings.

Applying that gap to the reported model, mask mAP50 0.6661 on the provided
split corresponds to roughly 0.655 on genuinely unseen ground.

Caveat: this model trains on 27,134 chips for 20 epochs rather than 37,681 for
30, so its absolute scores sit below the reported model's. The gap between its
two validation sets is the measurement, not its absolute level.

The provided split stays in use for the final area result, because the unknown
set is defined against it. Both numbers are reported.

Usage:
    python src/make_tile_split.py --root dataset --work /kaggle/working/data_tile
    python src/train.py --data /kaggle/working/tile_disjoint.yaml --epochs 20 --name tile-split
    python src/make_tile_split.py --evaluate runs/segment/tile-split/weights/best.pt
"""

import argparse
import os
import random
import re
import shutil
from pathlib import Path

import yaml


def tile_of(stem: str) -> str:
    """dop10rgb_32_4955_58875_05_hb_2025_chip_11 -> dop10rgb_32_4955_58875_05_hb_2025"""
    return re.sub(r"_chip_\d+$", "", stem)


def build(root: Path, work: Path, tile_frac: float, chip_frac: float, seed: int):
    random.seed(seed)
    shutil.rmtree(work, ignore_errors=True)

    by_tile = {}
    for p in sorted((root / "images" / "train").glob("*.png")):
        by_tile.setdefault(tile_of(p.stem), []).append(p.stem)

    tiles = sorted(by_tile)
    random.shuffle(tiles)
    cut = int(len(tiles) * tile_frac)
    train_tiles, held_tiles = tiles[:cut], tiles[cut:]

    train_chips, val_leaked = [], []
    for t in train_tiles:
        cs = sorted(by_tile[t])
        random.shuffle(cs)
        k = max(1, int(len(cs) * chip_frac))
        train_chips += cs[:k]
        val_leaked += cs[k:]

    val_disjoint = [c for t in held_tiles for c in by_tile[t]]

    def tiles_of(stems):
        return {tile_of(s) for s in stems}

    assert not (tiles_of(train_chips) & tiles_of(val_disjoint)), "a tile is in both sets"
    assert tiles_of(val_leaked) <= tiles_of(train_chips), "leaked val is not from train tiles"
    assert not (set(train_chips) & set(val_leaked)), "a chip is in both sets"

    for name, stems in [("train", train_chips), ("val_leaked", val_leaked),
                        ("val_disjoint", val_disjoint)]:
        img = work / "images" / name
        lbl = work / "labels" / name
        img.mkdir(parents=True, exist_ok=True)
        lbl.mkdir(parents=True, exist_ok=True)
        for s in stems:
            os.symlink(root / "images" / "train" / f"{s}.png", img / f"{s}.png")
            shutil.copy(root / "labels" / "train" / f"{s}.txt", lbl / f"{s}.txt")

    base = {"path": str(work), "train": "images/train", "names": {0: "roof"}}
    out = work.parent
    (out / "tile_disjoint.yaml").write_text(
        yaml.safe_dump({**base, "val": "images/val_disjoint"}))
    (out / "tile_leaked.yaml").write_text(
        yaml.safe_dump({**base, "val": "images/val_leaked"}))

    print(f"tiles        {len(tiles):,} -> {len(train_tiles):,} train, {len(held_tiles):,} held out")
    print(f"train chips  {len(train_chips):,}")
    print(f"val_leaked   {len(val_leaked):,}  unseen chips from SEEN tiles")
    print(f"val_disjoint {len(val_disjoint):,}  chips from UNSEEN tiles")
    print(f"\nyamls written to {out}")


def evaluate(weights: str, work: Path):
    from ultralytics import YOLO

    model = YOLO(weights)
    out = work.parent
    dis = model.val(data=str(out / "tile_disjoint.yaml"))
    lea = model.val(data=str(out / "tile_leaked.yaml"))

    print("\n" + "=" * 60)
    print(f"{'validation set':<24}{'mask mAP50':>13}{'mask mAP50-95':>15}")
    print("-" * 60)
    print(f"{'chips from SEEN tiles':<24}{lea.seg.map50:>13.4f}{lea.seg.map:>15.4f}")
    print(f"{'chips from UNSEEN tiles':<24}{dis.seg.map50:>13.4f}{dis.seg.map:>15.4f}")
    print("=" * 60)

    gap50 = lea.seg.map50 - dis.seg.map50
    gap95 = lea.seg.map - dis.seg.map
    print(f"\nleakage gap: {gap50:+.4f} mAP50, {gap95:+.4f} mAP50-95")
    print(f"relative:    {gap50 / dis.seg.map50:+.1%} on mAP50")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="dataset", help="dataset root with images/ and labels/")
    parser.add_argument("--work", default="data_tile",
                        help="where to build the split; on Kaggle use /kaggle/working/data_tile")
    parser.add_argument("--tile-frac", type=float, default=0.85,
                        help="share of tiles used for training")
    parser.add_argument("--chip-frac", type=float, default=0.85,
                        help="share of each training tile's chips used for training")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--evaluate", metavar="WEIGHTS",
                        help="skip building; score these weights on both validation sets")
    args = parser.parse_args()

    work = Path(args.work)
    if args.evaluate:
        evaluate(args.evaluate, work)
    else:
        build(Path(args.root), work, args.tile_frac, args.chip_frac, args.seed)


if __name__ == "__main__":
    main()
