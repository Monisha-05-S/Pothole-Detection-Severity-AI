
import sqlite3
import os

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATABASE_DIR = os.path.join(
    BASE_DIR,
    "database"
)

DATABASE_PATH = os.path.join(
    DATABASE_DIR,
    "potholesense.db"
)

os.makedirs(DATABASE_DIR, exist_ok=True)


# ==========================================
# VALID COMPLAINT STATUSES
# ==========================================

VALID_STATUSES = [
    "Submitted",
    "Verified",
    "In Progress",
    "Resolved"
]


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # USERS TABLE

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                email TEXT NOT NULL UNIQUE,

                phone TEXT,

                password TEXT NOT NULL,

                role TEXT NOT NULL DEFAULT 'user',

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        # AI ANALYSIS TABLE

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analyses (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                image_name TEXT NOT NULL,

                result TEXT NOT NULL,

                confidence REAL NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                location TEXT,

                latitude REAL,

                longitude REAL,

                status TEXT NOT NULL DEFAULT 'Submitted',

                FOREIGN KEY (user_id)
                REFERENCES users(id)

            )
        """)

        # MIGRATE EXISTING ANALYSIS TABLE

        cursor.execute(
            "PRAGMA table_info(analyses)"
        )

        existing_columns = [
            column["name"]
            for column in cursor.fetchall()
        ]

        migrations = {

            "location": """
                ALTER TABLE analyses
                ADD COLUMN location TEXT
            """,

            "latitude": """
                ALTER TABLE analyses
                ADD COLUMN latitude REAL
            """,

            "longitude": """
                ALTER TABLE analyses
                ADD COLUMN longitude REAL
            """,

            "status": """
                ALTER TABLE analyses
                ADD COLUMN status TEXT NOT NULL DEFAULT 'Submitted'
            """

        }

        for column, sql in migrations.items():

            if column not in existing_columns:

                cursor.execute(sql)

        # REPAIR VERIFICATION TABLE

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS repair_verifications (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                before_image TEXT NOT NULL,

                after_image TEXT NOT NULL,

                before_result TEXT NOT NULL,

                after_result TEXT NOT NULL,

                before_confidence REAL NOT NULL,

                after_confidence REAL NOT NULL,

                verification_result TEXT NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                REFERENCES users(id)

            )
        """)

        connection.commit()

        print("PotholeSense database initialized successfully.")

    finally:

        connection.close()


# ==========================================
# CONVERT DATABASE ROW TO DICTIONARY
# ==========================================

def row_to_dict(row):

    if row is None:
        return None

    return dict(row)


# ==========================================
# CREATE USER
# ==========================================

def create_user(
    name,
    email,
    phone,
    password,
    role="user"
):

    connection = get_connection()

    try:

        hashed_password = generate_password_hash(
            password
        )

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users (
                name,
                email,
                phone,
                password,
                role
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            email,
            phone,
            hashed_password,
            role
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

        connection.close()


# ==========================================
# GET USER BY EMAIL
# ==========================================

def get_user_by_email(email):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (email,))

        return row_to_dict(
            cursor.fetchone()
        )

    finally:

        connection.close()


# ==========================================
# VERIFY PASSWORD
# ==========================================

def verify_password(
    stored_password,
    entered_password
):

    if not stored_password:
        return False

    try:

        return check_password_hash(
            stored_password,
            entered_password
        )

    except (ValueError, TypeError):

        return False


# ==========================================
# AUTHENTICATE USER
# ==========================================

def authenticate_user(
    email,
    password,
    role
):

    user = get_user_by_email(email)

    if not user:
        return None

    if user["role"] != role:
        return None

    if not verify_password(
        user["password"],
        password
    ):
        return None

    return user


# ==========================================
# GET USER BY ID
# ==========================================

def get_user_by_id(user_id):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE id = ?
        """, (user_id,))

        return row_to_dict(
            cursor.fetchone()
        )

    finally:

        connection.close()


# ==========================================
# SAVE AI ANALYSIS
# ==========================================

def save_analysis(
    user_id,
    image_name,
    result,
    confidence,
    location=None,
    latitude=None,
    longitude=None
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO analyses (
                user_id,
                image_name,
                result,
                confidence,
                location,
                latitude,
                longitude,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            image_name,
            result,
            confidence,
            location,
            latitude,
            longitude,
            "Submitted"
        ))

        connection.commit()

        return cursor.lastrowid

    finally:

        connection.close()


# ==========================================
# GET USER ANALYSIS HISTORY
# ==========================================

def get_user_analyses(user_id):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM analyses
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,))

        return [
            dict(record)
            for record in cursor.fetchall()
        ]

    finally:

        connection.close()


# ==========================================
# GET ALL ANALYSES FOR ADMIN
# ==========================================

def get_all_analyses():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT

                analyses.*,

                users.name AS user_name,

                users.email AS user_email,

                users.phone AS user_phone

            FROM analyses

            INNER JOIN users

            ON analyses.user_id = users.id

            ORDER BY analyses.created_at DESC

        """)

        return [
            dict(record)
            for record in cursor.fetchall()
        ]

    finally:

        connection.close()


# ==========================================
# UPDATE COMPLAINT STATUS
# ==========================================

def update_analysis_status(
    analysis_id,
    new_status
):

    if new_status not in VALID_STATUSES:
        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE analyses

            SET status = ?

            WHERE id = ?

        """, (
            new_status,
            analysis_id
        ))

        connection.commit()

        return cursor.rowcount > 0

    finally:

        connection.close()


# ==========================================
# ADMIN DASHBOARD STATISTICS
# ==========================================

def get_admin_stats():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) AS total_users
            FROM users
            WHERE role = 'user'
        """)

        total_users = cursor.fetchone()["total_users"]

        cursor.execute("""
            SELECT COUNT(*) AS total_analyses
            FROM analyses
        """)

        total_analyses = cursor.fetchone()["total_analyses"]

        cursor.execute("""
            SELECT COUNT(*) AS potholes
            FROM analyses
            WHERE LOWER(result) = 'pothole'
        """)

        potholes = cursor.fetchone()["potholes"]

        cursor.execute("""
            SELECT COUNT(*) AS normal_roads
            FROM analyses
            WHERE LOWER(result) = 'normal'
        """)

        normal_roads = cursor.fetchone()["normal_roads"]

        cursor.execute("""
            SELECT COUNT(*) AS pending_complaints
            FROM analyses
            WHERE LOWER(result) = 'pothole'
            AND status != 'Resolved'
        """)

        pending_complaints = cursor.fetchone()["pending_complaints"]

        pothole_percentage = 0

        if total_analyses > 0:

            pothole_percentage = round(
                (potholes / total_analyses) * 100,
                2
            )

        return {

            "total_users": total_users,

            "total_analyses": total_analyses,

            "potholes": potholes,

            "normal_roads": normal_roads,

            "pothole_percentage": pothole_percentage,

            "pending_complaints": pending_complaints

        }

    finally:

        connection.close()


# ==========================================
# ADMIN STATISTICS COMPATIBILITY
# ==========================================

def get_admin_statistics():

    return get_admin_stats()


# ==========================================
# SAVE REPAIR VERIFICATION
# ==========================================

def save_repair_verification(
    user_id,
    before_image,
    after_image,
    before_result,
    after_result,
    before_confidence,
    after_confidence,
    verification_result
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO repair_verifications (

                user_id,

                before_image,

                after_image,

                before_result,

                after_result,

                before_confidence,

                after_confidence,

                verification_result

            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

        """, (
            user_id,
            before_image,
            after_image,
            before_result,
            after_result,
            before_confidence,
            after_confidence,
            verification_result
        ))

        connection.commit()

        return cursor.lastrowid

    finally:

        connection.close()


# ==========================================
# GET USER REPAIR VERIFICATIONS
# ==========================================

def get_user_repair_verifications(user_id):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM repair_verifications
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,))

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:

        connection.close()


# ==========================================
# GET ALL REPAIR VERIFICATIONS
# ==========================================

def get_all_repair_verifications():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT

                repair_verifications.*,

                users.name AS user_name,

                users.email AS user_email

            FROM repair_verifications

            INNER JOIN users

            ON repair_verifications.user_id = users.id

            ORDER BY repair_verifications.created_at DESC

        """)

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:

        connection.close()


# ==========================================
# INITIALIZE DATABASE
# ==========================================

initialize_database()
