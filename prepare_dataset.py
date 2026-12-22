
from pathlib import Path
import random
import shutil

# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent

SOURCE_DIR = PROJECT_DIR / "dataset_original"

OUTPUT_DIR = PROJECT_DIR / "dataset"

CLASSES = ["normal", "potholes"]

TRAIN_RATIO = 0.70
VAL_RATIO = 0.20
TEST_RATIO = 0.10

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

random.seed(42)


# ==========================================
# FIND CLASS FOLDERS
# ==========================================

def find_dataset_folder():

    candidates = [SOURCE_DIR]

    candidates.extend(
        folder for folder in SOURCE_DIR.rglob("*")
        if folder.is_dir()
    )

    for folder in candidates:

        if all((folder / class_name).is_dir() for class_name in CLASSES):
            return folder

    raise FileNotFoundError(
        "Could not find both normal and potholes folders. "
        "Check your extracted dataset structure."
    )


# ==========================================
# PREPARE DATASET
# ==========================================

def main():

    if not SOURCE_DIR.exists():
        raise FileNotFoundError(
            f"Dataset folder not found: {SOURCE_DIR}"
        )

    source = find_dataset_folder()

    print("\nDataset source:", source)

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)

    total_images = 0

    for class_name in CLASSES:

        class_folder = source / class_name

        images = [
            file for file in class_folder.iterdir()
            if file.is_file()
            and file.suffix.lower() in IMAGE_EXTENSIONS
        ]

        random.shuffle(images)

        if len(images) < 3:
            raise ValueError(
                f"Not enough images in {class_name} folder."
            )

        total = len(images)

        train_end = int(total * TRAIN_RATIO)
        val_end = train_end + int(total * VAL_RATIO)

        splits = {
            "train": images[:train_end],
            "val": images[train_end:val_end],
            "test": images[val_end:]
        }

        print(f"\nClass: {class_name}")
        print("Original images:", total)

        for split_name, split_images in splits.items():

            destination = (
                OUTPUT_DIR / split_name / class_name
            )

            destination.mkdir(
                parents=True,
                exist_ok=True
            )

            for image_file in split_images:

                shutil.copy2(
                    image_file,
                    destination / image_file.name
                )

            print(
                f"{split_name}: {len(split_images)} images"
            )

        total_images += total

    print("\n================================")
    print("DATASET PREPARATION COMPLETED")
    print("================================")
    print("Total images:", total_images)
    print("Output folder:", OUTPUT_DIR)
    print("\nDataset is ready for YOLOv8 classification training.")


if __name__ == "__main__":
    main()
