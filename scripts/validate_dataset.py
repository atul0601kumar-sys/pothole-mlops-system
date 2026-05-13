import argparse
import json
from collections import Counter
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image
import yaml

from app.utils.file_utils import file_sha256


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def parse_label_file(label_path: Path):
    boxes = []
    errors = []
    if not label_path.exists():
        return boxes, ["missing_label"]
    lines = label_path.read_text(encoding="utf-8").strip().splitlines()
    if not lines:
        return boxes, ["empty_annotation"]
    for index, line in enumerate(lines, start=1):
        parts = line.split()
        if len(parts) != 5:
            errors.append(f"invalid_format_line_{index}")
            continue
        class_id, x_center, y_center, width, height = map(float, parts)
        if any(value < 0 or value > 1 for value in [x_center, y_center, width, height]):
            errors.append(f"invalid_bbox_line_{index}")
        boxes.append((int(class_id), x_center, y_center, width, height))
    return boxes, errors


def resolve_label_path(image_path: Path) -> Path:
    image_dir = image_path.parent
    split_dir = image_dir.parent
    if image_dir.name == "images":
        return split_dir / "labels" / f"{image_path.stem}.txt"
    return image_path.with_suffix(".txt")


def load_images_from_dataset_yaml(dataset_yaml_path: Path) -> list[Path]:
    config = yaml.safe_load(dataset_yaml_path.read_text(encoding="utf-8"))
    base_path = Path(config.get("path", dataset_yaml_path.parent))
    if not base_path.is_absolute():
        base_path = (dataset_yaml_path.parent / base_path).resolve()

    image_paths: list[Path] = []
    for split_name in ("train", "val", "test"):
        split_value = config.get(split_name)
        if not split_value:
            continue
        split_path = Path(split_value)
        if not split_path.is_absolute():
            split_path = (base_path / split_path).resolve()
        if split_path.exists():
            image_paths.extend(
                [path for path in split_path.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS]
            )
    return image_paths


def main():
    parser = argparse.ArgumentParser(description="Validate YOLO dataset quality.")
    parser.add_argument("--data-dir", default="")
    parser.add_argument("--dataset-yaml", default="data/data.yaml")
    parser.add_argument("--output", default="reports/dataset_validation_report.json")
    args = parser.parse_args()

    if args.data_dir:
        data_dir = Path(args.data_dir)
        images = [path for path in data_dir.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS]
    else:
        images = load_images_from_dataset_yaml(Path(args.dataset_yaml))

    duplicate_map = {}
    corrupted_images = []
    missing_labels = []
    invalid_annotations = []
    empty_annotations = []
    class_counter = Counter()

    for image_path in images:
        try:
            with Image.open(image_path) as image:
                image.verify()
        except Exception:
            corrupted_images.append(str(image_path))
            continue

        file_hash = file_sha256(image_path)
        duplicate_map.setdefault(file_hash, []).append(str(image_path))

        label_path = resolve_label_path(image_path)
        boxes, errors = parse_label_file(label_path)
        if "missing_label" in errors:
            missing_labels.append(str(image_path))
        if "empty_annotation" in errors:
            empty_annotations.append(str(label_path))
        annotation_errors = [error for error in errors if error not in {"missing_label", "empty_annotation"}]
        if annotation_errors:
            invalid_annotations.append({"label": str(label_path), "errors": annotation_errors})
        for class_id, *_ in boxes:
            class_counter[class_id] += 1

    duplicates = [paths for paths in duplicate_map.values() if len(paths) > 1]
    total_objects = sum(class_counter.values())
    imbalance = {
        str(class_id): round(count / max(total_objects, 1), 4) for class_id, count in class_counter.items()
    }

    report = {
        "total_images": len(images),
        "corrupted_images": corrupted_images,
        "missing_labels": missing_labels,
        "duplicate_images": duplicates,
        "invalid_annotations": invalid_annotations,
        "empty_annotations": empty_annotations,
        "class_distribution": dict(class_counter),
        "class_imbalance_ratio": imbalance,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    markdown_path = output_path.with_suffix(".md")
    markdown_path.write_text(
        "\n".join(
            [
                "# Dataset Validation Report",
                f"- Total images: {report['total_images']}",
                f"- Corrupted images: {len(corrupted_images)}",
                f"- Missing labels: {len(missing_labels)}",
                f"- Duplicate image groups: {len(duplicates)}",
                f"- Invalid annotations: {len(invalid_annotations)}",
                f"- Empty annotations: {len(empty_annotations)}",
                f"- Class distribution: {dict(class_counter)}",
            ]
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
