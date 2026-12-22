
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "model" / "severity_best.pt"
VAL_DIR = BASE_DIR / "dataset_severity" / "val"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main():

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    model = YOLO(str(MODEL_PATH))

    names = model.names
    class_names = [names[i] for i in range(len(names))]
    class_to_index = {
        name: index for index, name in enumerate(class_names)
    }

    images = []

    for class_name in class_names:
        folder = VAL_DIR / class_name

        if not folder.is_dir():
            raise FileNotFoundError(f"Missing folder: {folder}")

        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                images.append((path, class_to_index[class_name]))

    if not images:
        raise ValueError("No validation images found.")

    print(f"\nEvaluating {len(images)} validation images...")

    confusion = [
        [0 for _ in class_names]
        for _ in class_names
    ]

    image_paths = [str(path) for path, _ in images]

    results = model.predict(
        source=image_paths,
        imgsz=224,
        batch=16,
        device="cpu",
        verbose=False
    )

    for (path, actual), result in zip(images, results):
        predicted = int(result.probs.top1)
        confusion[actual][predicted] += 1

    correct = sum(confusion[i][i] for i in range(len(class_names)))
    total = len(images)

    print("\nCONFUSION MATRIX")
    print("Rows = Actual | Columns = Predicted")
    print()

    print(f"{'Actual':12}", end="")

    for name in class_names:
        print(f"{name:12}", end="")

    print()

    for i, name in enumerate(class_names):
        print(f"{name:12}", end="")

        for value in confusion[i]:
            print(f"{value:<12}", end="")

        print()

    print("\nCLASS-WISE PERFORMANCE")
    print("-" * 65)

    precisions = []
    recalls = []
    f1_scores = []

    for i, name in enumerate(class_names):

        true_positive = confusion[i][i]
        actual_count = sum(confusion[i])
        predicted_count = sum(row[i] for row in confusion)

        precision = (
            true_positive / predicted_count
            if predicted_count else 0
        )

        recall = (
            true_positive / actual_count
            if actual_count else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        precisions.append(precision)
        recalls.append(recall)
        f1_scores.append(f1)

        print(
            f"{name:10} "
            f"Precision: {precision * 100:6.2f}% | "
            f"Recall: {recall * 100:6.2f}% | "
            f"F1: {f1 * 100:6.2f}% | "
            f"Images: {actual_count}"
        )

    print("\nOVERALL RESULTS")
    print("-" * 40)
    print(f"Correct predictions: {correct}/{total}")
    print(f"Accuracy: {correct / total * 100:.2f}%")
    print(f"Macro Precision: {sum(precisions) / len(precisions) * 100:.2f}%")
    print(f"Macro Recall: {sum(recalls) / len(recalls) * 100:.2f}%")
    print(f"Macro F1-score: {sum(f1_scores) / len(f1_scores) * 100:.2f}%")


if __name__ == "__main__":
    main()
