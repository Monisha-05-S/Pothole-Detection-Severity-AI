
import os
import csv
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import quote, unquote

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
OUTPUT_DIR = os.path.join(BASE_DIR, "dataset_severity")
CSV_PATH = os.path.join(OUTPUT_DIR, "labels.csv")

os.makedirs(OUTPUT_DIR, exist_ok=True)

SOURCES = {
    "train": os.path.join(DATASET_DIR, "train", "potholes"),
    "val": os.path.join(DATASET_DIR, "val", "potholes")
}

EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
VALID_LABELS = {"Low", "Medium", "High"}


HTML = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PotholeSense - Severity Labelling</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #f1f4f9;
    font-family: Arial, sans-serif;
    color: #1e293b;
}
header {
    background: #142d4e;
    color: white;
    padding: 22px;
    text-align: center;
}
header h2 { margin: 0 0 7px; }
header p { margin: 0; color: #cbd5e1; }
.container {
    max-width: 900px;
    margin: 25px auto;
    padding: 20px;
}
.panel {
    background: white;
    padding: 22px;
    border-radius: 12px;
    box-shadow: 0 3px 15px #00000012;
}
.stats {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 18px;
}
.stat {
    background: #edf3fa;
    padding: 12px 18px;
    border-radius: 8px;
}
#photo {
    width: 100%;
    height: 430px;
    object-fit: contain;
    background: #e5e7eb;
    border-radius: 9px;
}
.filename {
    text-align: center;
    margin: 14px 0;
    font-weight: bold;
    overflow-wrap: anywhere;
}
.buttons {
    display: flex;
    justify-content: center;
    gap: 12px;
    flex-wrap: wrap;
    margin: 18px 0;
}
button {
    border: 0;
    padding: 13px 22px;
    border-radius: 8px;
    font-weight: bold;
    cursor: pointer;
    font-size: 15px;
}
button:disabled { opacity: .4; cursor: not-allowed; }
.low { background: #d1fae5; color: #065f46; }
.medium { background: #fef3c7; color: #92400e; }
.high { background: #fee2e2; color: #991b1b; }
.navigation button { background: #e2e8f0; color: #1e293b; }
#message {
    text-align: center;
    min-height: 25px;
    font-weight: bold;
}
.progress {
    height: 10px;
    background: #e2e8f0;
    border-radius: 10px;
    overflow: hidden;
    margin: 15px 0;
}
#progressBar {
    height: 100%;
    width: 0;
    background: #2563eb;
}
.note {
    background: #f8fafc;
    padding: 14px;
    border-left: 4px solid #2563eb;
    margin-top: 18px;
    line-height: 1.6;
}
@media(max-width:600px) {
    #photo { height: 300px; }
    .container { padding: 10px; }
}
</style>
</head>

<body>

<header>
    <h2>PotholeSense</h2>
    <p>AI Pothole Severity Dataset Labelling</p>
</header>

<div class="container">
<div class="panel">

    <div class="stats">
        <div class="stat">Total: <b id="total">0</b></div>
        <div class="stat">Labelled: <b id="labelled">0</b></div>
        <div class="stat">Remaining: <b id="remaining">0</b></div>
    </div>

    <div class="progress">
        <div id="progressBar"></div>
    </div>

    <p id="position" style="text-align:center"></p>

    <img id="photo" alt="Pothole image">

    <div class="filename" id="filename"></div>

    <div class="buttons">
        <button class="low" onclick="assignLabel('Low')">
            Low Severity
        </button>

        <button class="medium" onclick="assignLabel('Medium')">
            Medium Severity
        </button>

        <button class="high" onclick="assignLabel('High')">
            High Severity
        </button>
    </div>

    <div class="buttons navigation">
        <button onclick="previousImage()">Previous</button>
        <button onclick="nextImage()">Next Unlabelled</button>
    </div>

    <p id="message">Loading images...</p>

    <div class="note">
        <b>Labelling guidelines</b><br>
        Low: Small, localized visible pothole damage.<br>
        Medium: Noticeable pothole with moderate visible damage.<br>
        High: Large or extensive visible pothole damage.<br><br>
        Judge only what is visible in the image. Do not assume
        actual pothole depth from a normal photograph.
    </div>

</div>
</div>

<script>
let images = [];
let currentIndex = 0;

async function loadImages() {
    const response = await fetch("/api/images");
    images = await response.json();

    if (!images.length) {
        document.getElementById("message").textContent =
            "No pothole images found. Check your dataset folders.";
        return;
    }

    updateStats();

    const firstUnlabelled = images.findIndex(item => !item.label);
    currentIndex = firstUnlabelled >= 0 ? firstUnlabelled : 0;

    showImage();
}

function updateStats() {
    const total = images.length;
    const labelled = images.filter(item => item.label).length;
    const remaining = total - labelled;

    document.getElementById("total").textContent = total;
    document.getElementById("labelled").textContent = labelled;
    document.getElementById("remaining").textContent = remaining;

    document.getElementById("progressBar").style.width =
        (total ? labelled / total * 100 : 0) + "%";
}

function showImage() {
    if (!images.length) return;

    const item = images[currentIndex];

    document.getElementById("photo").src = item.url;
    document.getElementById("filename").textContent =
        item.split.toUpperCase() + " | " + item.filename;

    document.getElementById("position").textContent =
        "Image " + (currentIndex + 1) + " of " + images.length;

    document.getElementById("message").textContent =
        item.label ? "Current label: " + item.label :
        "Not labelled yet";

    updateStats();
}

async function assignLabel(label) {
    const item = images[currentIndex];

    const response = await fetch("/api/label", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
            split: item.split,
            filename: item.filename,
            label: label
        })
    });

    const result = await response.json();

    if (!result.success) {
        document.getElementById("message").textContent =
            result.message || "Could not save label.";
        return;
    }

    item.label = label;
    updateStats();

    document.getElementById("message").textContent =
        "Saved: " + label;

    setTimeout(nextUnlabelled, 350);
}

function nextUnlabelled() {
    for (let i = currentIndex + 1; i < images.length; i++) {
        if (!images[i].label) {
            currentIndex = i;
            showImage();
            return;
        }
    }

    for (let i = 0; i < currentIndex; i++) {
        if (!images[i].label) {
            currentIndex = i;
            showImage();
            return;
        }
    }

    document.getElementById("message").textContent =
        "All images have been labelled! You can use Previous to review labels.";
}

function nextImage() {
    if (currentIndex < images.length - 1) {
        currentIndex++;
        showImage();
    }
}

function previousImage() {
    if (currentIndex > 0) {
        currentIndex--;
        showImage();
    }
}

loadImages();
</script>

</body>
</html>
"""


def load_labels():
    labels = {}

    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                key = (row["split"], row["filename"])
                labels[key] = row["severity"]

    return labels


def save_label(split, filename, severity):
    labels = load_labels()
    labels[(split, filename)] = severity

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["split", "filename", "severity"]
        )

        writer.writeheader()

        for (image_split, image_name), label in sorted(labels.items()):
            writer.writerow({
                "split": image_split,
                "filename": image_name,
                "severity": label
            })


class Handler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        content = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):

        if self.path == "/":
            content = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if self.path == "/api/images":
            labels = load_labels()
            images = []

            for split, folder in SOURCES.items():
                if not os.path.isdir(folder):
                    continue

                for filename in sorted(os.listdir(folder)):
                    if filename.lower().endswith(EXTENSIONS):
                        key = (split, filename)

                        images.append({
                            "split": split,
                            "filename": filename,
                            "label": labels.get(key),
                            "url": (
                                "/image/" + split + "/" +
                                quote(filename)
                            )
                        })

            self.send_json(images)
            return

        if self.path.startswith("/image/"):
            parts = self.path.split("/", 3)

            if len(parts) != 4:
                self.send_error(404)
                return

            split = parts[2]
            filename = os.path.basename(unquote(parts[3]))

            if split not in SOURCES:
                self.send_error(404)
                return

            file_path = os.path.join(SOURCES[split], filename)

            if not os.path.isfile(file_path):
                self.send_error(404)
                return

            content_type = (
                "image/png" if filename.lower().endswith(".png")
                else "image/jpeg"
            )

            with open(file_path, "rb") as file:
                content = file.read()

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        self.send_error(404)

    def do_POST(self):

        if self.path != "/api/label":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))

            split = data.get("split")
            filename = os.path.basename(data.get("filename", ""))
            severity = data.get("label")

            if split not in SOURCES:
                raise ValueError("Invalid dataset split.")

            if severity not in VALID_LABELS:
                raise ValueError("Invalid severity label.")

            image_path = os.path.join(SOURCES[split], filename)

            if not os.path.isfile(image_path):
                raise ValueError("Image not found.")

            save_label(split, filename, severity)

            self.send_json({"success": True})

        except Exception as error:
            self.send_json({
                "success": False,
                "message": str(error)
            }, 400)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)

    print("\nPotholeSense Severity Labelling Tool")
    print("Open: http://127.0.0.1:8000")
    print("Labels saved to:", CSV_PATH)
    print("Press CTRL+C to stop the server.\n")

    server.serve_forever()
