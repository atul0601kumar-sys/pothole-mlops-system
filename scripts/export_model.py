import argparse

from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser(description="Export YOLO model to another deployment format.")
    parser.add_argument("--model", default="models/production/best.pt")
    parser.add_argument("--format", default="onnx")
    args = parser.parse_args()

    model = YOLO(args.model)
    export_path = model.export(format=args.format)
    print(export_path)


if __name__ == "__main__":
    main()
