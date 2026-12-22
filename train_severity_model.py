
import os
import shutil
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset_severity"
PRETRAINED_MODEL = BASE_DIR / "yolov8n-cls.pt"

RUNS_DIR = BASE_DIR / "runs" / "classify"
RUN_NAME = "potholesense_severity_v1"

FINAL_MODEL_DIR = BASE_DIR / "model"
FINAL_MODEL_PATH = FINAL_MODEL_DIR / "severity_best.pt"

CLASSES = ["Normal", "Low", "Medium", "High"]
SPLITS = ["train", "val"]

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def count_images(folder):
    return sum(
        1 for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def validate_dataset():
    if not PRETRAINED_MODEL.is_file():
        raise FileNotFoundError(
            f"Pretrained model not found: {PRETRAINED_MODEL}"
        )

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(
            f"Dataset folder not found: {DATASET_DIR}"
        )

    print("\nDATASET VERIFICATION")
    print("=" * 40)

    for split in SPLITS:
        split_total = 0

        for class_name in CLASSES:
            folder = DATASET_DIR / split / class_name

            if not folder.is_dir():
                raise FileNotFoundError(
                    f"Missing class folder: {folder}"
                )

            count = count_images(folder)
            split_total += count

            if count == 0:
                raise ValueError(
                    f"No images found in {folder}"
                )

            print(f"{split:5} | {class_name:8} | {count}")

        print(f"{split.upper()} TOTAL: {split_total}\n")


def main():
    validate_dataset()

    print("Loading pretrained YOLOv8 classification model...")

    model = YOLO(str(PRETRAINED_MODEL))

    print("Starting four-class severity training...")

    model.train(
        data=str(DATASET_DIR),
        epochs=30,
        imgsz=224,
        batch=16,
        workers=0,
        patience=8,
        seed=42,
        project=str(RUNS_DIR),
        name=RUN_NAME,
        exist_ok=True,
        plots=True,
        verbose=True
    )

    best_model = RUNS_DIR / RUN_NAME / "weights" / "best.pt"

    if not best_model.is_file():
        raise FileNotFoundError(
            f"Training completed but best.pt was not found: {best_model}"
        )

    FINAL_MODEL_DIR.mkdir(parents=True, exist_ok=True)

    shutil.copy2(best_model, FINAL_MODEL_PATH)

    trained_model = YOLO(str(FINAL_MODEL_PATH))

    print("\nTRAINING COMPLETED")
    print("=" * 40)
    print("Model saved to:", FINAL_MODEL_PATH)
    print("Model classes:", trained_model.names)


if __name__ == "__main__":
    main()
