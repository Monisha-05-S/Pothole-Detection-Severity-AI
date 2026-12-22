
from pathlib import Path
from ultralytics import YOLO
import shutil

# Project directory
BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "model"

MODEL_DIR.mkdir(exist_ok=True)

# Check dataset
if not (DATASET_DIR / "train").exists():
    raise FileNotFoundError("Training dataset not found!")

if not (DATASET_DIR / "val").exists():
    raise FileNotFoundError("Validation dataset not found!")

print("===================================")
print("POTHOLESENSE - YOLOv8 TRAINING")
print("===================================")

# Load pretrained YOLOv8 classification model
model = YOLO("yolov8n-cls.pt")

# Train model
results = model.train(
    data=str(DATASET_DIR),
    epochs=15,
    imgsz=224,
    batch=16,
    workers=0,
    project=str(BASE_DIR / "runs"),
    name="potholesense",
    exist_ok=True
)

# Locate best trained weights
best_weights = BASE_DIR / "runs" / "potholesense" / "weights" / "best.pt"

if not best_weights.exists():
    raise FileNotFoundError("Training completed, but best.pt was not found.")

# Copy trained model to project model folder
destination = MODEL_DIR / "best.pt"

shutil.copy2(best_weights, destination)

print("\n===================================")
print("TRAINING COMPLETED SUCCESSFULLY!")
print("===================================")
print("Trained model saved at:")
print(destination)
