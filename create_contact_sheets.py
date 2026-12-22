
import os
import math
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SOURCES = {
    "train": os.path.join(BASE_DIR, "dataset", "train", "potholes"),
    "val": os.path.join(BASE_DIR, "dataset", "val", "potholes")
}

OUTPUT_DIR = os.path.join(
    BASE_DIR, "dataset_severity", "review"
)

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

COLUMNS = 5
ROWS = 8
THUMB_WIDTH = 180
THUMB_HEIGHT = 130
LABEL_HEIGHT = 35
IMAGES_PER_SHEET = COLUMNS * ROWS

os.makedirs(OUTPUT_DIR, exist_ok=True)

try:
    font = ImageFont.truetype("arial.ttf", 13)
except OSError:
    font = ImageFont.load_default()


def create_sheets(split, folder):

    if not os.path.isdir(folder):
        print("Folder not found:", folder)
        return

    filenames = sorted(
        name for name in os.listdir(folder)
        if name.lower().endswith(IMAGE_EXTENSIONS)
    )

    print(f"\n{split}: {len(filenames)} images")

    for start in range(0, len(filenames), IMAGES_PER_SHEET):

        batch = filenames[start:start + IMAGES_PER_SHEET]

        sheet = Image.new(
            "RGB",
            (
                COLUMNS * THUMB_WIDTH,
                ROWS * (THUMB_HEIGHT + LABEL_HEIGHT)
            ),
            "white"
        )

        draw = ImageDraw.Draw(sheet)

        for index, filename in enumerate(batch):

            image_path = os.path.join(folder, filename)

            try:
                image = Image.open(image_path).convert("RGB")
                image.thumbnail((THUMB_WIDTH - 10, THUMB_HEIGHT - 10))

                column = index % COLUMNS
                row = index // COLUMNS

                x = column * THUMB_WIDTH
                y = row * (THUMB_HEIGHT + LABEL_HEIGHT)

                image_x = x + (THUMB_WIDTH - image.width) // 2
                image_y = y + (THUMB_HEIGHT - image.height) // 2

                sheet.paste(image, (image_x, image_y))

                draw.text(
                    (x + 5, y + THUMB_HEIGHT + 2),
                    filename[:25],
                    fill="black",
                    font=font
                )

            except Exception as error:
                print("Could not open:", filename, error)

        sheet_number = start // IMAGES_PER_SHEET + 1

        output_name = f"{split}_potholes_{sheet_number}.jpg"
        output_path = os.path.join(OUTPUT_DIR, output_name)

        sheet.save(output_path, quality=90)

        print("Created:", output_path)


for split, folder in SOURCES.items():
    create_sheets(split, folder)

print("\nContact sheet generation completed.")
