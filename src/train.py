"""
Train the rooftop instance segmentation model.

The data is already chipped and labelled in YOLO segmentation format, so this
reads it directly. Chips are 512 x 512, so imgsz must be 512 - not the YOLO
default of 640, which would silently upscale every image.

Run on Kaggle with the GPU accelerator on. Check the printed device line.

Usage:
    python src/train.py --data /kaggle/working/data.yaml

On Kaggle, build that data.yaml first: copy the labels into /kaggle/working and
symlink the images there. /kaggle/input is read-only and ultralytics needs to
write a labels.cache next to the labels.
"""

import argparse

import torch
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="path to dataset.yaml")
    parser.add_argument("--model", default="yolo11n-seg.pt",
                        help="yolo11n-seg.pt to start, yolo11s-seg.pt if the small one underfits")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=512, help="chips are 512x512 - do not change without reason")
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--fraction", type=float, default=1.0,
                        help="train on a fraction of the data, e.g. 0.1 for a fast first run")
    parser.add_argument("--name", default="rooftop-full")
    args = parser.parse_args()

    if torch.cuda.is_available():
        print(f"device: GPU, {torch.cuda.get_device_name(0)}")
        device = 0
    else:
        print("WARNING: no GPU found. 37,681 training images on CPU is not feasible.")
        print("On Kaggle: Settings -> Accelerator -> GPU, then restart the session.")
        device = "cpu"

    model = YOLO(args.model)

    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        fraction=args.fraction,
        device=device,
        name=args.name,
        patience=10,        # stop if validation stops improving - saves GPU quota
        seed=42,            # reproducible, so the report's numbers can be regenerated
        plots=True,         # writes the loss and PR curves for the report
        val=True,
    )

    metrics = model.val()
    print("\nValidation results (these go in the report as-is)")
    print(f"  mask mAP50     {metrics.seg.map50:.4f}")
    print(f"  mask mAP50-95  {metrics.seg.map:.4f}")
    print(f"  box  mAP50     {metrics.box.map50:.4f}")


if __name__ == "__main__":
    main()
