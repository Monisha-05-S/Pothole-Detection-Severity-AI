
import os
import uuid
import sqlite3
from functools import wraps

from flask import (
    Flask,
    request,
    jsonify,
    session,
    send_from_directory
)

from werkzeug.utils import secure_filename

from backend import database


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Original binary model: retained for repair verification
MODEL_PATH = os.path.join(
    BASE_DIR, "model", "best.pt"
)

# New four-class severity model
SEVERITY_MODEL_PATH = os.path.join(
    BASE_DIR, "model", "severity_best.pt"
)

UPLOAD_FOLDER = os.path.join(
    BASE_DIR, "uploads"
)

REPAIR_UPLOAD_FOLDER = os.path.join(
    UPLOAD_FOLDER, "repairs"
)

# Existing project database
DATABASE_PATH = os.path.join(
    BASE_DIR, "database", "potholesense.db"
)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

MAX_FILE_SIZE = 10 * 1024 * 1024

VALID_STATUSES = [
    "Submitted",
    "Verified",
    "In Progress",
    "Resolved"
]

SEVERITY_CLASSES = [
    "Normal",
    "Low",
    "Medium",
    "High"
]

SEVERITY_PRIORITY = {
    "Normal": "No Repair Required",
    "Low": "Low Priority",
    "Medium": "Medium Priority",
    "High": "High Priority"
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPAIR_UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)


# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(
    __name__,
    static_folder=BASE_DIR,
    static_url_path=""
)

app.secret_key = os.environ.get(
    "POTHOLESENSE_SECRET",
    "development-only-change-this-secret"
)

app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

database.initialize_database()

# ==========================================
# ADMIN ACCOUNT CREATION FOR RENDER
# ==========================================

def create_hosted_admin():

    admin_name = os.environ.get(
        "POTHOLESENSE_ADMIN_NAME", ""
    ).strip()

    admin_email = os.environ.get(
        "POTHOLESENSE_ADMIN_EMAIL", ""
    ).strip().lower()

    admin_phone = os.environ.get(
        "POTHOLESENSE_ADMIN_PHONE", ""
    ).strip()

    admin_password = os.environ.get(
        "POTHOLESENSE_ADMIN_PASSWORD", ""
    )

    # Check configuration

    values = [
        admin_name,
        admin_email,
        admin_phone,
        admin_password
    ]

    if not any(values):
        print("Admin setup skipped.")
        return

    if not all(values):
        raise RuntimeError(
            "Please configure all admin environment variables."
        )

    if "@" not in admin_email:
        raise RuntimeError("Invalid admin email.")

    if len(admin_phone) != 10 or not admin_phone.isdigit():
        raise RuntimeError("Admin phone must contain 10 digits.")

    if len(admin_password) < 12:
        raise RuntimeError(
            "Admin password must contain at least 12 characters."
        )

    # Check existing account

    existing_admin = database.get_user_by_email(
        admin_email
    )

    if existing_admin:

        if existing_admin.get("role") == "admin":
            print("Admin account already exists.")
            return

        raise RuntimeError(
            "This email already belongs to a normal user."
        )

    # Create admin account

    created = database.create_user(
        admin_name,
        admin_email,
        admin_phone,
        admin_password,
        role="admin"
    )

    if not created:
        raise RuntimeError(
            "Admin account creation failed."
        )

    print("Admin account created successfully!")


# ==========================================
# AUTOMATIC HOSTED ADMIN CREATION
# ==========================================

create_hosted_admin()
# ==========================================
# SEVERITY DATABASE STORAGE
# ==========================================

def initialize_severity_storage():

    """
    Stores four-class severity predictions separately
    from the original analysis table.

    This preserves compatibility with the existing database.py.
    """

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS analysis_severity (
                analysis_id INTEGER PRIMARY KEY,
                severity TEXT NOT NULL,
                severity_confidence REAL NOT NULL,
                priority TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()


def save_severity_metadata(
    analysis_id,
    severity,
    confidence,
    priority
):

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.execute("""
            INSERT OR REPLACE INTO analysis_severity
            (
                analysis_id,
                severity,
                severity_confidence,
                priority
            )
            VALUES (?, ?, ?, ?)
        """, (
            analysis_id,
            severity,
            confidence,
            priority
        ))

        connection.commit()


def get_severity_metadata(analysis_ids):

    """
    Returns severity information indexed by analysis ID.
    """

    if not analysis_ids:
        return {}

    placeholders = ",".join(
        "?" for _ in analysis_ids
    )

    query = f"""
        SELECT
            analysis_id,
            severity,
            severity_confidence,
            priority
        FROM analysis_severity
        WHERE analysis_id IN ({placeholders})
    """

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            query,
            analysis_ids
        ).fetchall()

    return {
        row["analysis_id"]: {
            "severity": row["severity"],
            "severity_confidence": row["severity_confidence"],
            "priority": row["priority"]
        }
        for row in rows
    }


def get_all_severity_statistics():

    counts = {
        class_name: 0
        for class_name in SEVERITY_CLASSES
    }

    with sqlite3.connect(DATABASE_PATH) as connection:

        rows = connection.execute("""
            SELECT severity, COUNT(*)
            FROM analysis_severity
            GROUP BY severity
        """).fetchall()

    for severity, count in rows:

        if severity in counts:
            counts[severity] = count

    return counts


initialize_severity_storage()


# ==========================================
# AI MODELS
# ==========================================

model = None
severity_model = None


def get_model():

    """
    Loads the original binary classification model.

    Used by before/after repair verification.
    """

    global model

    if model is None:

        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Original model not found at model/best.pt"
            )

        from ultralytics import YOLO

        print("Loading original PotholeSense AI model...")

        model = YOLO(MODEL_PATH)

        print("Original binary model loaded successfully!")

    return model


def get_severity_model():

    """
    Loads the new four-class severity model.

    Classes:
    Normal, Low, Medium, High.
    """

    global severity_model

    if severity_model is None:

        if not os.path.exists(SEVERITY_MODEL_PATH):
            raise FileNotFoundError(
                "Severity model not found at model/severity_best.pt"
            )

        from ultralytics import YOLO

        print("Loading PotholeSense Severity AI model...")

        severity_model = YOLO(SEVERITY_MODEL_PATH)

        print(
            "Four-class severity model loaded successfully!"
        )

        print(
            "Model classes:",
            severity_model.names
        )

    return severity_model


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def response(message, status=200, **extra):

    data = {"message": message}
    data.update(extra)

    return jsonify(data), status


def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def login_required(role=None):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return response(
                    "Please log in first.", 401
                )

            if role and session.get("role") != role:
                return response(
                    "You are not authorized.", 403
                )

            return function(*args, **kwargs)

        return wrapper

    return decorator


def get_optional_coordinates():

    latitude = request.form.get(
        "latitude", ""
    ).strip()

    longitude = request.form.get(
        "longitude", ""
    ).strip()

    location = request.form.get(
        "location", ""
    ).strip()

    if not latitude and not longitude:
        return location or None, None, None

    if not latitude or not longitude:
        raise ValueError(
            "Both latitude and longitude are required."
        )

    try:
        latitude = float(latitude)
        longitude = float(longitude)

    except ValueError:
        raise ValueError(
            "Invalid location coordinates."
        )

    if not (-90 <= latitude <= 90):
        raise ValueError("Invalid latitude.")

    if not (-180 <= longitude <= 180):
        raise ValueError("Invalid longitude.")

    return location or None, latitude, longitude


def get_unique_filename(prefix, original_filename):

    safe_filename = secure_filename(original_filename)

    if "." not in safe_filename:
        raise ValueError("Invalid image filename.")

    extension = safe_filename.rsplit(
        ".", 1
    )[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported image format.")

    return f"{prefix}_{uuid.uuid4().hex}.{extension}"


# ==========================================
# ORIGINAL BINARY CLASSIFICATION
# ==========================================

def get_prediction(image_path):

    """
    Uses the original model to classify an image as
    Pothole or Normal.

    Retained for before/after repair verification.
    """

    ai_model = get_model()

    results = ai_model.predict(
        source=image_path,
        imgsz=224,
        verbose=False
    )

    result = results[0]

    if result.probs is None:
        raise ValueError(
            "The original model is not a classification model."
        )

    class_index = int(result.probs.top1)
    confidence = float(result.probs.top1conf)

    class_name = str(
        result.names[class_index]
    ).strip().lower()

    if "pothole" in class_name:
        prediction = "Pothole"

    elif "normal" in class_name:
        prediction = "Normal"

    else:
        raise ValueError(
            f"Unknown binary model class: {class_name}"
        )

    return prediction, round(confidence * 100, 2)


# ==========================================
# FOUR-CLASS SEVERITY CLASSIFICATION
# ==========================================

def get_severity_prediction(image_path):

    """
    Uses the new severity model.

    Returns:
        severity: Normal / Low / Medium / High
        confidence: prediction confidence percentage
        result: Pothole / Normal for existing compatibility
        priority: repair priority recommendation
    """

    ai_model = get_severity_model()

    results = ai_model.predict(
        source=image_path,
        imgsz=224,
        verbose=False
    )

    result = results[0]

    if result.probs is None:
        raise ValueError(
            "The severity model is not a classification model."
        )

    class_index = int(result.probs.top1)

    confidence = float(
        result.probs.top1conf
    )

    class_name = str(
        result.names[class_index]
    ).strip().capitalize()

    if class_name not in SEVERITY_CLASSES:
        raise ValueError(
            f"Unknown severity model class: {class_name}"
        )

    severity = class_name

    if severity == "Normal":
        prediction = "Normal"
    else:
        prediction = "Pothole"

    priority = SEVERITY_PRIORITY[severity]

    return {
        "result": prediction,
        "severity": severity,
        "confidence": round(confidence * 100, 2),
        "priority": priority
    }


# ==========================================
# HISTORY ENRICHMENT
# ==========================================

def enrich_analysis_records(records):

    """
    Adds severity data to existing database history
    without changing the original analysis records.
    """

    if not records:
        return []

    analysis_ids = [
        int(item["id"])
        for item in records
    ]

    metadata = get_severity_metadata(analysis_ids)

    enriched = []

    for item in records:

        analysis_id = int(item["id"])

        severity_info = metadata.get(
            analysis_id,
            {}
        )

        enriched.append({
            "id": item["id"],
            "user_id": item.get("user_id"),
            "user_name": item.get("user_name"),
            "user_email": item.get("user_email"),
            "user_phone": item.get("user_phone"),
            "image_name": item["image_name"],
            "result": item["result"],
            "confidence": item["confidence"],
            "severity": severity_info.get(
                "severity",
                "Not Available"
            ),
            "severity_confidence": severity_info.get(
                "severity_confidence"
            ),
            "priority": severity_info.get(
                "priority",
                "Not Available"
            ),
            "created_at": item["created_at"],
            "location": item.get("location"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "status": item.get("status", "Submitted")
        })

    return enriched


# ==========================================
# FRONTEND ROUTES
# ==========================================

@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/login")
def login_page():
    return send_from_directory(BASE_DIR, "login.html")


@app.route("/register")
def register_page():
    return send_from_directory(BASE_DIR, "register.html")


@app.route("/user-dashboard")
@login_required("user")
def user_dashboard_page():
    return send_from_directory(
        BASE_DIR, "user-dashboard.html"
    )


@app.route("/repair-verification")
@login_required("user")
def repair_verification_page():
    return send_from_directory(
        BASE_DIR, "repair-verification.html"
    )


@app.route("/admin-dashboard")
@login_required("admin")
def admin_dashboard_page():
    return send_from_directory(
        BASE_DIR, "admin-dashboard.html"
    )


# ==========================================
# REGISTRATION
# ==========================================

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    phone = data.get("phone", "").strip()
    password = data.get("password", "")

    if not all([name, email, phone, password]):
        return response(
            "Please fill in all required fields.", 400
        )

    if len(phone) != 10 or not phone.isdigit():
        return response(
            "Enter a valid 10-digit phone number.", 400
        )

    if len(password) < 8:
        return response(
            "Password must contain at least 8 characters.", 400
        )

    if "@" not in email:
        return response(
            "Enter a valid email address.", 400
        )

    created = database.create_user(
        name, email, phone, password
    )

    if not created:
        return response(
            "An account with this email already exists.", 409
        )

    return response(
        "Registration successful. Please log in.", 201
    )


# ==========================================
# LOGIN
# ==========================================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", "user")

    if role not in ("user", "admin"):
        return response("Invalid account type.", 400)

    if not email or not password:
        return response(
            "Email and password are required.", 400
        )

    user = database.authenticate_user(
        email, password, role
    )

    if not user:
        return response(
            "Invalid email, password, or account type.", 401
        )

    session.clear()

    session["user_id"] = user["id"]
    session["name"] = user["name"]
    session["email"] = user["email"]
    session["role"] = user["role"]

    destination = (
        "/admin-dashboard"
        if user["role"] == "admin"
        else "/user-dashboard"
    )

    return response(
        "Login successful.",
        destination=destination,
        user={
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return response("Logged out successfully.")


# ==========================================
# CURRENT USER
# ==========================================

@app.route("/api/me", methods=["GET"])
@login_required()
def current_user():

    return jsonify({
        "id": session["user_id"],
        "name": session["name"],
        "email": session["email"],
        "role": session["role"]
    })


# ==========================================
# USER IMAGE ANALYSIS - NEW SEVERITY MODEL
# ==========================================

@app.route("/api/analyze", methods=["POST"])
@login_required("user")
def analyze_image():

    if "image" not in request.files:
        return response("Please select an image.", 400)

    image = request.files["image"]

    if not image.filename:
        return response("No image selected.", 400)

    if not allowed_file(image.filename):
        return response(
            "Only JPG, JPEG, and PNG images are allowed.", 400
        )

    try:
        location, latitude, longitude = (
            get_optional_coordinates()
        )

    except ValueError as error:
        return response(str(error), 400)

    original_name = secure_filename(image.filename)

    try:
        unique_name = get_unique_filename(
            "analysis", original_name
        )

    except ValueError as error:
        return response(str(error), 400)

    image_path = os.path.join(
        UPLOAD_FOLDER, unique_name
    )

    try:

        image.save(image_path)

        # Run the new four-class severity model
        ai_result = get_severity_prediction(image_path)

        prediction = ai_result["result"]
        severity = ai_result["severity"]
        confidence = ai_result["confidence"]
        priority = ai_result["priority"]

        # Preserve the existing binary result in the original
        # analysis table for dashboard compatibility.
        analysis_id = database.save_analysis(
            session["user_id"],
            original_name,
            prediction,
            confidence,
            location,
            latitude,
            longitude
        )

        # Save the new severity information separately.
        save_severity_metadata(
            analysis_id,
            severity,
            confidence,
            priority
        )

        return jsonify({
            "message": "Image analysis completed successfully.",
            "analysis_id": analysis_id,

            # Existing compatibility fields
            "result": prediction,
            "confidence": confidence,

            # New severity fields
            "severity": severity,
            "severity_confidence": confidence,
            "priority": priority,

            "location": location,
            "latitude": latitude,
            "longitude": longitude,
            "status": "Submitted"
        }), 200

    except FileNotFoundError as error:
        return response(str(error), 503)

    except Exception:

        app.logger.exception(
            "PotholeSense severity analysis failed"
        )

        return response(
            "Image analysis failed. Please try another image.",
            500
        )

    finally:

        if os.path.exists(image_path):
            os.remove(image_path)


# ==========================================
# AI-ASSISTED REPAIR VERIFICATION
# USES ORIGINAL BINARY MODEL
# ==========================================

@app.route("/api/repair/verify", methods=["POST"])
@login_required("user")
def verify_repair():

    if "before_image" not in request.files:
        return response(
            "Please upload the before-repair image.", 400
        )

    if "after_image" not in request.files:
        return response(
            "Please upload the after-repair image.", 400
        )

    before_file = request.files["before_image"]
    after_file = request.files["after_image"]

    if not before_file.filename:
        return response(
            "Before-repair image is missing.", 400
        )

    if not after_file.filename:
        return response(
            "After-repair image is missing.", 400
        )

    if not allowed_file(before_file.filename):
        return response(
            "Before image must be JPG, JPEG or PNG.", 400
        )

    if not allowed_file(after_file.filename):
        return response(
            "After image must be JPG, JPEG or PNG.", 400
        )

    try:

        before_name = get_unique_filename(
            "before", before_file.filename
        )

        after_name = get_unique_filename(
            "after", after_file.filename
        )

    except ValueError as error:
        return response(str(error), 400)

    before_path = os.path.join(
        REPAIR_UPLOAD_FOLDER, before_name
    )

    after_path = os.path.join(
        REPAIR_UPLOAD_FOLDER, after_name
    )

    verification_id = None

    try:

        before_file.save(before_path)
        after_file.save(after_path)

        # Keep binary classification for repair comparison.
        before_result, before_confidence = (
            get_prediction(before_path)
        )

        after_result, after_confidence = (
            get_prediction(after_path)
        )

        if (
            before_result == "Pothole"
            and after_result == "Normal"
        ):
            verification_result = "Potentially Repaired"

        elif (
            before_result == "Pothole"
            and after_result == "Pothole"
        ):
            verification_result = "Pothole Still Detected"

        elif (
            before_result == "Normal"
            and after_result == "Normal"
        ):
            verification_result = (
                "No Pothole Detected in Either Image"
            )

        else:
            verification_result = (
                "Pothole Detected in After Image"
            )

        verification_id = database.save_repair_verification(
            user_id=session["user_id"],
            before_image=before_name,
            after_image=after_name,
            before_result=before_result,
            after_result=after_result,
            before_confidence=before_confidence,
            after_confidence=after_confidence,
            verification_result=verification_result
        )

        return jsonify({
            "message": "Repair verification completed.",
            "verification_id": verification_id,
            "before_result": before_result,
            "before_confidence": before_confidence,
            "after_result": after_result,
            "after_confidence": after_confidence,
            "verification_result": verification_result
        }), 200

    except FileNotFoundError as error:
        return response(str(error), 503)

    except Exception:

        app.logger.exception("Repair verification failed")

        return response(
            "Repair verification failed. Please try again.",
            500
        )

    finally:

        if verification_id is None:

            for image_path in [before_path, after_path]:

                if os.path.exists(image_path):
                    os.remove(image_path)


# ==========================================
# USER STATISTICS
# ==========================================

@app.route("/api/user/stats", methods=["GET"])
@login_required("user")
def user_statistics():

    records = database.get_user_analyses(
        session["user_id"]
    )

    potholes = sum(
        1 for item in records
        if item["result"].lower() == "pothole"
    )

    normal = sum(
        1 for item in records
        if item["result"].lower() == "normal"
    )

    return jsonify({
        "total": len(records),
        "potholes": potholes,
        "normal": normal
    })


# ==========================================
# USER HISTORY
# ==========================================

@app.route("/api/user/history", methods=["GET"])
@login_required("user")
def user_history():

    records = database.get_user_analyses(
        session["user_id"]
    )

    enriched_records = enrich_analysis_records(records)

    return jsonify([
        {
            "id": item["id"],
            "image_name": item["image_name"],
            "result": item["result"],
            "confidence": item["confidence"],
            "severity": item["severity"],
            "severity_confidence": item["severity_confidence"],
            "priority": item["priority"],
            "created_at": item["created_at"],
            "location": item.get("location"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "status": item.get("status", "Submitted")
        }
        for item in enriched_records
    ])


# ==========================================
# ADMIN STATISTICS
# ==========================================

@app.route("/api/admin/stats", methods=["GET"])
@login_required("admin")
def admin_statistics():

    statistics = database.get_admin_statistics()

    return jsonify(statistics)


# ==========================================
# ADMIN SEVERITY STATISTICS
# ==========================================

@app.route(
    "/api/admin/severity-stats",
    methods=["GET"]
)
@login_required("admin")
def admin_severity_statistics():

    counts = get_all_severity_statistics()

    return jsonify({
        "total": sum(counts.values()),
        "severity": counts
    })


# ==========================================
# ADMIN HISTORY
# ==========================================

@app.route("/api/admin/history", methods=["GET"])
@login_required("admin")
def admin_history():

    records = database.get_all_analyses()

    enriched_records = enrich_analysis_records(records)

    return jsonify([
        {
            "id": item["id"],
            "user_id": item["user_id"],
            "user_name": item["user_name"],
            "user_email": item["user_email"],
            "user_phone": item.get("user_phone"),
            "image_name": item["image_name"],
            "result": item["result"],
            "confidence": item["confidence"],
            "severity": item["severity"],
            "severity_confidence": item["severity_confidence"],
            "priority": item["priority"],
            "created_at": item["created_at"],
            "location": item.get("location"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "status": item.get("status", "Submitted")
        }
        for item in enriched_records
    ])


# ==========================================
# ADMIN REPAIR VERIFICATION HISTORY
# ==========================================

@app.route(
    "/api/admin/repair-verifications",
    methods=["GET"]
)
@login_required("admin")
def admin_repair_verifications():

    try:

        records = database.get_all_repair_verifications()

        return jsonify({
            "success": True,
            "total": len(records),
            "verifications": records
        }), 200

    except Exception:

        app.logger.exception(
            "Admin repair verification history failed"
        )

        return response(
            "Unable to load repair verification records.",
            500
        )


# ==========================================
# ADMIN REPAIR IMAGE PREVIEW
# ==========================================

@app.route(
    "/api/admin/repair-image/<path:filename>",
    methods=["GET"]
)
@login_required("admin")
def admin_repair_image(filename):

    if os.path.basename(filename) != filename:
        return response(
            "Invalid image filename.", 400
        )

    if not allowed_file(filename):
        return response(
            "Unsupported image format.", 400
        )

    repair_folder = os.path.abspath(
        REPAIR_UPLOAD_FOLDER
    )

    image_path = os.path.abspath(
        os.path.join(repair_folder, filename)
    )

    if os.path.commonpath(
        [repair_folder, image_path]
    ) != repair_folder:
        return response(
            "Invalid image path.", 400
        )

    if not os.path.isfile(image_path):
        return response(
            "Repair image not found.", 404
        )

    return send_from_directory(
        repair_folder,
        filename
    )


# ==========================================
# ADMIN UPDATE COMPLAINT STATUS
# ==========================================

@app.route(
    "/api/admin/complaint/<int:analysis_id>/status",
    methods=["PUT"]
)
@login_required("admin")
def update_complaint_status(analysis_id):

    data = request.get_json(silent=True) or {}

    new_status = data.get("status", "")

    if not isinstance(new_status, str):
        return response(
            "Invalid complaint status.", 400
        )

    new_status = new_status.strip()

    if new_status not in VALID_STATUSES:
        return response(
            "Invalid complaint status.",
            400,
            valid_statuses=VALID_STATUSES
        )

    updated = database.update_analysis_status(
        analysis_id, new_status
    )

    if not updated:
        return response(
            "Complaint record not found.", 404
        )

    return jsonify({
        "message": "Complaint status updated successfully.",
        "complaint_status": new_status,
        "analysis_id": analysis_id
    }), 200


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    return response(
        "Uploaded files must not exceed 10 MB in total.",
        413
    )


@app.errorhandler(404)
def page_not_found(error):

    return response(
        "Requested page or API was not found.",
        404
    )


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":

    print("--------------------------------------")
    print(" PotholeSense Backend Starting...")
    print("--------------------------------------")

    print("Website: http://127.0.0.1:5000")
    print("Original model:", MODEL_PATH)
    print("Severity model:", SEVERITY_MODEL_PATH)
    print("Database:", DATABASE_PATH)
    print("Repair Uploads:", REPAIR_UPLOAD_FOLDER)

    print("--------------------------------------")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
