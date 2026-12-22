
import os
import csv
import shutil
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_PATH = os.path.join(BASE_DIR, "dataset_severity", "labels.csv")
SOURCE_DIR = os.path.join(BASE_DIR, "dataset")
OUTPUT_DIR = os.path.join(BASE_DIR, "dataset_severity")

CLASSES = ["Normal", "Low", "Medium", "High"]
SPLITS = ["train", "val"]

EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

# Read and validate severity labels
if not os.path.isfile(CSV_PATH):
    raise FileNotFoundError("labels.csv was not found.")

with open(CSV_PATH, "r", newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

if not rows:
    raise ValueError("No severity labels found.")

seen = set()

for row in rows:
    split = row["split"]
    filename = os.path.basename(row["filename"])
    severity = row["severity"]

    if split not in SPLITS:
        raise ValueError(f"Invalid split: {split}")

    if severity not in ("Low", "Medium", "High"):
        raise ValueError(f"Invalid severity: {severity}")

    key = (split, filename)

    if key in seen:
        raise ValueError(f"Duplicate label found: {key}")

    seen.add(key)

    source = os.path.join(SOURCE_DIR, split, "potholes", filename)

    if not os.path.isfile(source):
        raise FileNotFoundError(f"Missing source image: {source}")

# Create output directories
for split in SPLITS:
    for class_name in CLASSES:
        os.makedirs(
            os.path.join(OUTPUT_DIR, split, class_name),
            exist_ok=True
        )

# Rebuild generated class folders so old label assignments
# cannot remain in the wrong class.
for split in SPLITS:
    for class_name in CLASSES:
        folder = os.path.join(OUTPUT_DIR, split, class_name)

        for filename in os.listdir(folder):
            if filename.lower().endswith(EXTENSIONS):
                os.remove(os.path.join(folder, filename))

# Copy pothole images according to their saved labels
for row in rows:
    split = row["split"]
    filename = os.path.basename(row["filename"])
    severity = row["severity"]

    source = os.path.join(
        SOURCE_DIR, split, "potholes", filename
    )

    destination = os.path.join(
        OUTPUT_DIR, split, severity, filename
    )

    shutil.copy2(source, destination)

# Copy normal-road images
for split in SPLITS:
    normal_source = os.path.join(
        SOURCE_DIR, split, "normal"
    )

    if not os.path.isdir(normal_source):
        raise FileNotFoundError(normal_source)

    for filename in os.listdir(normal_source):
        if filename.lower().endswith(EXTENSIONS):
            source = os.path.join(normal_source, filename)

            destination = os.path.join(
                OUTPUT_DIR, split, "Normal", filename
            )

            shutil.copy2(source, destination)

# Display final counts
print("\nPOTHOLESENSE SEVERITY DATASET")
print("=" * 40)

grand_total = 0

for split in SPLITS:
    print(f"\n{split.upper()}")

    split_total = 0

    for class_name in CLASSES:
        folder = os.path.join(OUTPUT_DIR, split, class_name)

        count = sum(
            1 for filename in os.listdir(folder)
            if filename.lower().endswith(EXTENSIONS)
        )

        print(f"{class_name:10}: {count}")

        split_total += count

    print("Split total:", split_total)
    grand_total += split_total

print("\nGRAND TOTAL:", grand_total)
print("\nDataset preparation completed successfully.")
