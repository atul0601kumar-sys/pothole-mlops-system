# Dataset Documentation

Expected format is YOLO detection format.

## Directory Layout

- `data/raw/`: source assets before cleaning
- `data/processed/`: training-ready dataset
- `data/retraining_candidates/`: low-confidence, failed, or uncertain production samples

## Label Format

Each image should have a matching `.txt` label file with:

`class_id x_center y_center width height`

All coordinates must be normalized between `0` and `1`.

## Validation Coverage

The dataset validator checks:

- Missing labels
- Corrupted images
- Duplicate images
- Invalid bounding boxes
- Empty annotations
- Class imbalance
