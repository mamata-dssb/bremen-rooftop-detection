"""
Train the rooftop instance segmentation model.

The data is already chipped and labelled in YOLO segmentation format, so this
reads it directly.

The defaults are the settings that produced the reported model: yolo11s-seg,
30 epochs, 512 px, batch 24, two T4 GPUs, 4.87 hours of training time. Running
this with no arguments other than --data reproduces mask mAP50 0.6661 and
mAP50-95 0.4530 on the provided validation split.

Three defaults are not the ultralytics defaults, and the reason matters:

    imgsz=512       chips are 512 x 512. The ultralytics default of 640 would
                    upscale every image. Tested: 640 with mask_ratio 2 scored
                    0.6626 mask mAP50, worse than 512, at 1.8x the time.
    degrees=180     orthophotos are taken straight down, so a roof has no
                    correct orientation. The default is 0.
    flipud=0.5      same reason. The default is 0.
    scale=0.25      every chip is at exactly 10 cm per pixel, so there is far
                    less scale variation to simulate than the 0.5 default
                    assumes.

On Kaggle, build data.yaml first: copy the labels into /kaggle/working and
symlink the images there. /kaggle/input is read-only and ultralytics needs to
write a labels.cache next to the labels.

Usage:
    python src/train.py --data /kaggle/working/data.yaml
"""

import argparse

import torch
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="path to dataset.yaml")
    parser.add_argument("--model", default="yolo11s-seg.pt",
                        help="yolo11s-seg.pt is the reported model; yolo11n-seg.pt scored 0.030 lower")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--imgsz", type=int, default=512,
                        help="chips are 512x512; 640 was tested and was worse")
    parser.add_argument("--batch", type=int, default=24)
    parser.add_argument("--fraction", type=float, default=1.0,
                        help="train on a fraction of the data, e.g. 0.02 for a smoke run")
    parser.add_argument("--name", default="rooftop-s30")
    args = parser.parse_args()

    n_gpu = torch.cuda.device_count()
    if n_gpu >= 2:
        device = [0, 1]
    elif n_gpu == 1:
        device = 0
    else:
        device = "cpu"
        print("WARNING: no GPU found. 37,681 training images on CPU is not feasible.")
        print("On Kaggle: Settings -> Accelerator -> GPU T4 x2, then restart the session.")

    for i in range(n_gpu):
        print(f"device {i}: {torch.cuda.get_device_name(i)}")

    model = YOLO(args.model)

    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        fraction=args.fraction,
        device=device,
        name=args.name,
        patience=10,
        seed=42,
        plots=True,
        val=True,
        cos_lr=True,
        close_mosaic=5,
        degrees=180.0,
        flipud=0.5,
        fliplr=0.5,
        scale=0.25,
    )

    metrics = model.val()
    print("\nValidation results on the provided split")
    print(f"  mask mAP50     {metrics.seg.map50:.4f}")
    print(f"  mask mAP50-95  {metrics.seg.map:.4f}")
    print(f"  box  mAP50     {metrics.box.map50:.4f}")
    print("\nThe provided split leaks at the tile level. See make_tile_split.py")
    print("for the measurement: these numbers are optimistic by about 1.7%.")


if __name__ == "__main__":
    main()
