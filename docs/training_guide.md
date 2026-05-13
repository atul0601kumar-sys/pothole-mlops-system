# Training Guide

Training is driven by `configs/training.yaml`. Update dataset path, hyperparameters, and run metadata there before starting a run.

## Steps

1. Prepare YOLO-format dataset under `data/processed/`.
2. Update `data/data.yaml` to match the dataset split paths and class names.
3. Validate the dataset:

```bash
python scripts/validate_dataset.py
```

4. Launch training:

```bash
python scripts/train.py --config configs/training.yaml
```

## Outputs

- Weights are saved by Ultralytics into the configured project folder.
- Training parameters and metrics are tracked in MLflow.
- `best.pt` and `last.pt` are logged as artifacts.
