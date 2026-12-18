import os
import hmac
import psycopg2
from psycopg2.extras import RealDictCursor
from io import BytesIO
from flask import (
    Flask, request, redirect, url_for,
    session, flash, render_template_string,
    jsonify, send_file, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")

DATABASE_URL = os.environ.get("DATABASE_URL")
DEVICE_TOKEN = os.environ.get("DEVICE_TOKEN")


# DATABASE CONNECTION
def get_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured.")

    return psycopg2.connect(DATABASE_URL)


# CREATE DATABASE TABLES
def initialize_database():
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        username TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        role TEXT NOT NULL DEFAULT 'Supervisor'
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS safety_records (
                        id SERIAL PRIMARY KEY,
                        worker_id TEXT,
                        safety_score INTEGER,
                        status TEXT,
                        missing_ppe TEXT,
                        detection_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS safety_alerts (
                        id SERIAL PRIMARY KEY,
                        worker_id TEXT,
                        alert_message TEXT,
                        alert_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        image_data BYTEA
                    )
                """)

    finally:
        connection.close()


# LOGIN CHECK
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)

    return wrapper


# HOME PAGE
@app.route("/")
@login_required
def home():
    return redirect(url_for("dashboard"))


# SIGNUP PAGE
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("signup"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return redirect(url_for("signup"))

        connection = get_connection()

        try:
            with connection:
                with connection.cursor() as cursor:

                    cursor.execute(
                        "SELECT COUNT(*) FROM users WHERE role = 'Admin'"
                    )
                    admin_exists = cursor.fetchone()[0] > 0

                    role = "Supervisor" if admin_exists else "Admin"

                    cursor.execute("""
                        INSERT INTO users
                        (username, email, password, role)
                        VALUES (%s, %s, %s, %s)
                    """, (
                        username,
                        email,
                        generate_password_hash(password),
                        role
                    ))

            flash("Account created. Please log in.")

            return redirect(url_for("login"))

        except psycopg2.errors.UniqueViolation:
            flash("This email is already registered.")
            return redirect(url_for("signup"))

        finally:
            connection.close()

    return render_template_string("""
        <h2>SAFE WATCH - Sign Up</h2>
        {% for message in get_flashed_messages() %}
            <p>{{ message }}</p>
        {% endfor %}
        <form method="POST">
            <input name="username" placeholder="Username" required><br><br>
            <input name="email" type="email" placeholder="Email" required><br><br>
            <input name="password" type="password" placeholder="Password" required><br><br>
            <button type="submit">Create Account</button>
        </form>
        <p><a href="/login">Already registered? Login</a></p>
    """)


# LOGIN PAGE
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()

        try:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    "SELECT * FROM users WHERE email = %s",
                    (email,)
                )
                user = cursor.fetchone()

            if user and check_password_hash(user["password"], password):

                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.")

        finally:
            connection.close()

    return render_template_string("""
        <h2>SAFE WATCH - Login</h2>
        {% for message in get_flashed_messages() %}
            <p>{{ message }}</p>
        {% endfor %}
        <form method="POST">
            <input name="email" type="email" placeholder="Email" required><br><br>
            <input name="password" type="password" placeholder="Password" required><br><br>
            <button type="submit">Login</button>
        </form>
        <p><a href="/signup">Create an account</a></p>
    """)


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():

    connection = get_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE status = 'HIGH RISK') AS high_risk
                FROM safety_records
            """)
            summary = cursor.fetchone()

            cursor.execute("""
                SELECT * FROM safety_records
                ORDER BY detection_time DESC
                LIMIT 100
            """)
            records = cursor.fetchall()

    finally:
        connection.close()

    return render_template_string("""
        <h1>SAFE WATCH Dashboard</h1>

        <p>Welcome, {{ session.username }} ({{ session.role }})</p>

        <p>Total Records: {{ summary.total }}</p>
        <p>High Risk Records: {{ summary.high_risk }}</p>

        <p>
            <a href="/alerts">View Alerts</a> |
            <a href="/logout">Logout</a>
        </p>

        <h2>Worker Safety Records</h2>

        <table border="1" cellpadding="8">
            <tr>
                <th>Worker</th>
                <th>Score</th>
                <th>Status</th>
                <th>Missing PPE</th>
                <th>Time</th>
            </tr>

            {% for record in records %}
            <tr>
                <td>{{ record.worker_id }}</td>
                <td>{{ record.safety_score }}</td>
                <td>{{ record.status }}</td>
                <td>{{ record.missing_ppe }}</td>
                <td>{{ record.detection_time }}</td>
            </tr>
            {% endfor %}
        </table>
    """, summary=summary, records=records)


# ALERTS PAGE
@app.route("/alerts")
@login_required
def alerts():

    connection = get_connection()

    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, worker_id, alert_message, alert_time
                FROM safety_alerts
                ORDER BY alert_time DESC
                LIMIT 100
            """)
            alert_list = cursor.fetchall()

    finally:
        connection.close()

    return render_template_string("""
        <h1>SAFE WATCH Alerts</h1>
        <p><a href="/dashboard">Dashboard</a> |
           <a href="/logout">Logout</a></p>

        {% for alert in alert_list %}
            <hr>
            <h3>{{ alert.worker_id }}</h3>
            <p>{{ alert.alert_message }}</p>
            <p>{{ alert.alert_time }}</p>
            <img src="/alert_image/{{ alert.id }}" width="250"
                 onerror="this.style.display='none'">
        {% else %}
            <p>No alerts available.</p>
        {% endfor %}
    """, alert_list=alert_list)


# DISPLAY ALERT IMAGE
@app.route("/alert_image/<int:alert_id>")
@login_required
def alert_image(alert_id):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT image_data FROM safety_alerts WHERE id = %s",
                (alert_id,)
            )
            result = cursor.fetchone()

    finally:
        connection.close()

    if not result or not result[0]:
        abort(404)

    return send_file(
        BytesIO(bytes(result[0])),
        mimetype="image/jpeg"
    )


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# VERIFY WORKPLACE LAPTOP
def verify_device():

    supplied_token = request.headers.get("X-Device-Token", "")

    if not DEVICE_TOKEN or not supplied_token:
        return False

    return hmac.compare_digest(supplied_token, DEVICE_TOKEN)


# API: RECEIVE WORKER RECORDS
@app.route("/api/records", methods=["POST"])
def receive_records():

    if not verify_device():
        return jsonify({"error": "Unauthorized device"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    records = data.get("records", [])

    if not isinstance(records, list) or len(records) > 500:
        return jsonify({"error": "Invalid records list"}), 400

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                for record in records:

                    if not isinstance(record, dict):
                        continue

                    cursor.execute("""
                        INSERT INTO safety_records
                        (worker_id, safety_score, status, missing_ppe)
                        VALUES (%s, %s, %s, %s)
                    """, (
                        str(record.get("worker_id", "Unknown"))[:100],
                        max(0, min(100, int(record.get("safety_score", 0)))),
                        str(record.get("status", "UNKNOWN"))[:50],
                        str(record.get("missing_ppe", ""))[:1000]
                    ))

        return jsonify({
            "message": "Records received",
            "count": len(records)
        })

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid record values"}), 400

    finally:
        connection.close()


# API: RECEIVE WORKER ALERTS AND PHOTOS
@app.route("/api/alerts", methods=["POST"])
def receive_alert():

    if not verify_device():
        return jsonify({"error": "Unauthorized device"}), 401

    worker_id = request.form.get("worker_id", "Unknown")[:100]
    message = request.form.get("alert_message", "")[:1000]

    photo = request.files.get("image")
    image_data = photo.read(2 * 1024 * 1024 + 1) if photo else None

    if image_data and len(image_data) > 2 * 1024 * 1024:
        return jsonify({"error": "Image must be under 2 MB"}), 400

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO safety_alerts
                    (worker_id, alert_message, image_data)
                    VALUES (%s, %s, %s)
                """, (worker_id, message, image_data))

        return jsonify({"message": "Alert received"})

    finally:
        connection.close()


# START APPLICATION
initialize_database()

if __name__ == "__main__":
    app.run(debug=False)