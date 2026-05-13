# Model Registry Guide

The model registry is intentionally lightweight and stored in `model_registry/registry.json`.

## Register a model

```bash
python scripts/register_model.py --version v2 --dataset-version v2 --model-path reports/training_runs/.../best.pt
```

Optional metrics can be attached with `--metrics-file`.

## Promote a model

```bash
python scripts/promote_model.py --version v2 --target-status production
```

Promotion updates the registry status and copies the file into the corresponding `models/` environment folder.
