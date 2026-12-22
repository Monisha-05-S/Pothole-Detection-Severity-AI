
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "model" / "best.pt"
TEST_DIR = BASE_DIR / "dataset" / "test"

# Load trained model
model = YOLO(str(MODEL_PATH))

correct = 0
total = 0

print("\n========== POTHOLESENSE MODEL TEST ==========\n")

for class_folder in ["normal", "potholes"]:

    folder = TEST_DIR / class_folder

    for image_path in folder.iterdir():

        if image_path.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
            continue

        result = model.predict(
            source=str(image_path),
            verbose=False
        )[0]

        predicted_index = result.probs.top1
        predicted_class = model.names[predicted_index]
        confidence = float(result.probs.top1conf) * 100

        predicted_class = str(predicted_class).lower()

        expected = class_folder.lower()

        is_correct = predicted_class == expected

        if is_correct:
            correct += 1

        total += 1

        print(
            f"{image_path.name} | "
            f"Expected: {expected} | "
            f"Predicted: {predicted_class} | "
            f"Confidence: {confidence:.2f}% | "
            f"{'CORRECT' if is_correct else 'WRONG'}"
        )

print("\n============================================")

if total:
    accuracy = (correct / total) * 100

    print(f"Total test images: {total}")
    print(f"Correct predictions: {correct}")
    print(f"Incorrect predictions: {total - correct}")
    print(f"Test accuracy: {accuracy:.2f}%")

print("============================================")
