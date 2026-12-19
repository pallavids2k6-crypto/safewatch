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
def home():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>SAFE WATCH | Intelligent Safety Monitoring</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
                font-family: Arial, sans-serif;
            }

            body {
                background: #f2f5f9;
                color: #182438;
            }

            nav {
                background: #101827;
                color: white;
                padding: 20px 7%;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 15px;
            }

            .logo {
                font-size: 25px;
                font-weight: bold;
                color: #38bdf8;
            }

            nav a {
                color: white;
                text-decoration: none;
                margin-left: 20px;
                font-size: 14px;
            }

            nav a:hover {
                color: #38bdf8;
            }

            .hero {
                min-height: 520px;
                padding: 100px 8%;
                background: linear-gradient(120deg, #101827, #203b5b);
                color: white;
                display: flex;
                align-items: center;
            }

            .hero-content {
                max-width: 750px;
            }

            .hero h1 {
                font-size: 48px;
                line-height: 1.2;
                margin-bottom: 20px;
            }

            .hero p {
                font-size: 18px;
                line-height: 1.7;
                color: #d4dfed;
                margin-bottom: 30px;
            }

            .btn {
                display: inline-block;
                background: #0ea5e9;
                color: white;
                padding: 14px 25px;
                border-radius: 6px;
                text-decoration: none;
                font-weight: bold;
                margin-right: 10px;
            }

            .btn:hover {
                background: #0284c7;
            }

            .section {
                padding: 65px 8%;
                text-align: center;
            }

            .section h2 {
                font-size: 30px;
                margin-bottom: 15px;
            }

            .section p {
                color: #64748b;
                line-height: 1.7;
            }

            .features {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 22px;
                margin-top: 35px;
            }

            .feature {
                background: white;
                padding: 28px;
                border-radius: 10px;
                box-shadow: 0 3px 15px #00000010;
            }

            .feature h3 {
                margin-bottom: 12px;
                color: #087bb5;
            }

            footer {
                background: #101827;
                color: #cbd5e1;
                text-align: center;
                padding: 25px;
            }

            @media(max-width: 650px) {
                nav {
                    flex-direction: column;
                    align-items: flex-start;
                }

                nav a {
                    margin: 5px 10px 5px 0;
                }

                .hero h1 {
                    font-size: 34px;
                }
            }
        </style>
    </head>
    <body>

        <nav>
            <div class="logo">SAFE WATCH</div>
            <div>
                <a href="/">Home</a>
                <a href="#about">About</a>
                <a href="#features">Features</a>
                <a href="/login">Login</a>
                <a href="/signup">Signup</a>
            </div>
        </nav>

        <section class="hero">
            <div class="hero-content">
                <h1>Intelligent Workplace Safety Monitoring</h1>
                <p>
                    An AI-powered PPE compliance monitoring system
                    designed to detect safety equipment, track workers,
                    calculate safety scores and identify workplace risks.
                </p>
                <a class="btn" href="/login">Get Started</a>
                <a class="btn" href="#features">Explore Features</a>
            </div>
        </section>

        <section class="section" id="about">
            <h2>About SAFE WATCH</h2>
            <p>
                SAFE WATCH uses computer vision and deep learning
                to monitor Personal Protective Equipment compliance
                and support safer workplace environments.
            </p>
        </section>

        <section class="section" id="features">
            <h2>Our Features</h2>
            <div class="features">
                <div class="feature">
                    <h3>AI Detection</h3>
                    <p>YOLO-based detection of workers and protective equipment.</p>
                </div>
                <div class="feature">
                    <h3>Worker Tracking</h3>
                    <p>Track individual workers and associate their PPE.</p>
                </div>
                <div class="feature">
                    <h3>Risk Analysis</h3>
                    <p>Weighted safety scoring and critical PPE violation detection.</p>
                </div>
                <div class="feature">
                    <h3>Safety Alerts</h3>
                    <p>Identify high-risk conditions and display safety alerts.</p>
                </div>
                <div class="feature">
                    <h3>Analytics Dashboard</h3>
                    <p>View worker safety records and compliance statistics.</p>
                </div>
                <div class="feature">
                    <h3>Cloud Reporting</h3>
                    <p>Access shared safety reports through the online website.</p>
                </div>
            </div>
        </section>

        <footer>
            Intelligent workplace safety monitoring through
            computer vision and PPE compliance analysis.
        </footer>

    </body>
    </html>
    """)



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
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (
                        WHERE status = 'HIGH RISK'
                    ) AS high_risk,
                    COUNT(DISTINCT worker_id) AS workers,
                    COALESCE(
                        ROUND(AVG(safety_score)::numeric, 1), 0
                    ) AS avg_score
                FROM safety_records
            """)
            summary = cursor.fetchone()

            cursor.execute("""
                SELECT *
                FROM safety_records
                ORDER BY detection_time DESC
                LIMIT 100
            """)
            records = cursor.fetchall()

            cursor.execute("""
                SELECT COUNT(*) AS total_alerts
                FROM safety_alerts
            """)
            alert_summary = cursor.fetchone()

    finally:
        connection.close()

    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SAFE WATCH | Dashboard</title>

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: Arial, sans-serif;
}

body {
    background: #f1f5f9;
    color: #172033;
}

.sidebar {
    position: fixed;
    left: 0;
    top: 0;
    width: 245px;
    height: 100vh;
    background: #101827;
    color: white;
    padding: 28px 18px;
}

.logo {
    font-size: 23px;
    font-weight: bold;
    margin-bottom: 8px;
}

.logo span {
    color: #38bdf8;
}

.subtitle {
    font-size: 10px;
    color: #94a3b8;
    letter-spacing: 1px;
    margin-bottom: 40px;
}

.menu-title {
    font-size: 11px;
    color: #64748b;
    margin: 25px 10px 12px;
    text-transform: uppercase;
}

.sidebar a {
    display: block;
    text-decoration: none;
    color: #cbd5e1;
    padding: 14px;
    border-radius: 8px;
    margin-bottom: 8px;
    font-size: 14px;
}

.sidebar a:hover,
.sidebar a.active {
    background: #2563eb;
    color: white;
}

.main {
    margin-left: 245px;
    padding: 30px;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    margin-bottom: 30px;
    flex-wrap: wrap;
}

.topbar h1 {
    font-size: 27px;
}

.welcome {
    color: #64748b;
    font-size: 13px;
    margin-top: 7px;
}

.admin {
    background: #dbeafe;
    color: #1d4ed8;
    padding: 10px 16px;
    border-radius: 20px;
    font-size: 13px;
}

.cards {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-bottom: 28px;
}

.card {
    background: white;
    border-radius: 14px;
    padding: 23px;
    box-shadow: 0 3px 12px rgba(0,0,0,.04);
    border: 1px solid #e2e8f0;
}

.card-label {
    color: #64748b;
    font-size: 13px;
}

.card h2 {
    font-size: 30px;
    margin: 17px 0 5px;
}

.card-icon {
    font-size: 25px;
}

.blue { color: #2563eb; }
.red { color: #dc2626; }
.purple { color: #7c3aed; }
.green { color: #059669; }

.panel {
    background: white;
    border-radius: 14px;
    padding: 24px;
    margin-bottom: 25px;
    border: 1px solid #e2e8f0;
    box-shadow: 0 3px 12px rgba(0,0,0,.04);
}

.panel h2 {
    font-size: 19px;
    margin-bottom: 20px;
}

.table-wrap {
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 650px;
}

th {
    background: #f8fafc;
    color: #64748b;
    font-size: 12px;
    text-align: left;
    padding: 15px;
}

td {
    padding: 15px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 13px;
}

.status {
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: bold;
    display: inline-block;
}

.high {
    background: #fee2e2;
    color: #b91c1c;
}

.compliant {
    background: #dcfce7;
    color: #15803d;
}

.other {
    background: #fef3c7;
    color: #92400e;
}

.empty {
    text-align: center;
    color: #94a3b8;
    padding: 30px;
}

@media(max-width: 950px) {
    .cards {
        grid-template-columns: repeat(2, 1fr);
    }
}

@media(max-width: 650px) {
    .sidebar {
        position: relative;
        width: 100%;
        height: auto;
    }

    .main {
        margin-left: 0;
        padding: 18px;
    }

    .cards {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>

<aside class="sidebar">
    <div class="logo">🛡 SAFE <span>WATCH</span></div>
    <div class="subtitle">INTELLIGENT SAFETY MONITORING</div>

    <div class="menu-title">MAIN MENU</div>

    <a href="/dashboard" class="active">▦ &nbsp; Dashboard</a>
    <a href="/alerts">⚠ &nbsp; Safety Alerts</a>

    <div class="menu-title">ACCOUNT</div>

    <a href="/logout">↪ &nbsp; Logout</a>
</aside>

<main class="main">

    <div class="topbar">
        <div>
            <h1>Dashboard Overview</h1>
            <p class="welcome">
                Welcome, {{ session.username }} · Your workplace safety summary
            </p>
        </div>

        <div class="admin">
            {{ session.role }} Account
        </div>
    </div>

    <section class="cards">

        <div class="card">
            <div class="card-icon blue">▤</div>
            <p class="card-label">Total Records</p>
            <h2>{{ summary.total }}</h2>
        </div>

        <div class="card">
            <div class="card-icon red">⚠</div>
            <p class="card-label">High Risk Records</p>
            <h2>{{ summary.high_risk }}</h2>
        </div>

        <div class="card">
            <div class="card-icon purple">♙</div>
            <p class="card-label">Workers Monitored</p>
            <h2>{{ summary.workers }}</h2>
        </div>

        <div class="card">
            <div class="card-icon green">✓</div>
            <p class="card-label">Average Safety Score</p>
            <h2>{{ summary.avg_score }}%</h2>
        </div>

    </section>

    <section class="panel">
        <h2>Safety Monitoring Summary</h2>

        <p style="color:#64748b;font-size:14px;line-height:2">
            Total worker records:
            <strong>{{ summary.total }}</strong><br>

            High-risk records:
            <strong style="color:#dc2626">
                {{ summary.high_risk }}
            </strong><br>

            Total safety alerts:
            <strong>{{ alert_summary.total_alerts }}</strong>
        </p>
    </section>

    <section class="panel">
        <h2>Recent Worker Safety Records</h2>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>WORKER</th>
                        <th>SAFETY SCORE</th>
                        <th>STATUS</th>
                        <th>MISSING PPE</th>
                        <th>DETECTION TIME</th>
                    </tr>
                </thead>

                <tbody>
                    {% for record in records %}
                    <tr>
                        <td><strong>{{ record.worker_id }}</strong></td>

                        <td>{{ record.safety_score }}%</td>

                        <td>
                            {% if record.status == 'HIGH RISK' %}
                                <span class="status high">
                                    HIGH RISK
                                </span>
                            {% elif record.status == 'COMPLIANT' %}
                                <span class="status compliant">
                                    COMPLIANT
                                </span>
                            {% else %}
                                <span class="status other">
                                    {{ record.status }}
                                </span>
                            {% endif %}
                        </td>

                        <td>{{ record.missing_ppe or 'None' }}</td>

                        <td>{{ record.detection_time }}</td>
                    </tr>

                    {% else %}
                    <tr>
                        <td colspan="5" class="empty">
                            No worker records available yet.
                            Start workplace monitoring to receive records.
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </section>

</main>

</body>
</html>
""", summary=summary, records=records,
       alert_summary=alert_summary)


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
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SAFE WATCH | Safety Alerts</title>

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: Arial, sans-serif;
}

body {
    background: #f1f5f9;
    color: #172033;
}

.sidebar {
    position: fixed;
    left: 0;
    top: 0;
    width: 245px;
    height: 100vh;
    background: #101827;
    color: white;
    padding: 28px 18px;
}

.logo {
    font-size: 23px;
    font-weight: bold;
    margin-bottom: 8px;
}

.logo span {
    color: #38bdf8;
}

.subtitle {
    font-size: 10px;
    color: #94a3b8;
    letter-spacing: 1px;
    margin-bottom: 40px;
}

.menu-title {
    font-size: 11px;
    color: #64748b;
    margin: 25px 10px 12px;
}

.sidebar a {
    display: block;
    text-decoration: none;
    color: #cbd5e1;
    padding: 14px;
    border-radius: 8px;
    margin-bottom: 8px;
    font-size: 14px;
}

.sidebar a:hover,
.sidebar a.active {
    background: #2563eb;
    color: white;
}

.main {
    margin-left: 245px;
    padding: 30px;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 30px;
    gap: 15px;
    flex-wrap: wrap;
}

.topbar h1 {
    font-size: 27px;
}

.welcome {
    color: #64748b;
    font-size: 13px;
    margin-top: 7px;
}

.admin {
    background: #dbeafe;
    color: #1d4ed8;
    padding: 10px 16px;
    border-radius: 20px;
    font-size: 13px;
}

.alert-card {
    background: white;
    border: 1px solid #fecaca;
    border-left: 5px solid #dc2626;
    border-radius: 12px;
    padding: 23px;
    margin-bottom: 18px;
    box-shadow: 0 3px 12px rgba(0,0,0,.04);
}

.alert-card h3 {
    color: #b91c1c;
    margin-bottom: 12px;
    font-size: 18px;
}

.alert-card p {
    color: #475569;
    font-size: 14px;
    margin-bottom: 10px;
    line-height: 1.6;
}

.alert-card img {
    display: block;
    width: 100%;
    max-width: 320px;
    border-radius: 10px;
    margin-top: 15px;
    border: 1px solid #e2e8f0;
}

.empty {
    background: white;
    border-radius: 12px;
    padding: 55px 20px;
    text-align: center;
    color: #64748b;
    border: 1px solid #e2e8f0;
}

@media(max-width: 650px) {
    .sidebar {
        position: relative;
        width: 100%;
        height: auto;
    }

    .main {
        margin-left: 0;
        padding: 18px;
    }
}
</style>
</head>

<body>

<aside class="sidebar">
    <div class="logo">🛡 SAFE <span>WATCH</span></div>
    <div class="subtitle">INTELLIGENT SAFETY MONITORING</div>

    <div class="menu-title">MAIN MENU</div>

    <a href="/dashboard">▦ &nbsp; Dashboard</a>
    <a href="/alerts" class="active">⚠ &nbsp; Safety Alerts</a>

    <div class="menu-title">ACCOUNT</div>

    <a href="/logout">↪ &nbsp; Logout</a>
</aside>

<main class="main">

    <div class="topbar">
        <div>
            <h1>Safety Alerts</h1>
            <p class="welcome">
                Review workplace safety violations and high-risk warnings.
            </p>
        </div>

        <div class="admin">
            {{ session.role }} Account
        </div>
    </div>

    {% for alert in alert_list %}

    <div class="alert-card">
        <h3>⚠ HIGH RISK ALERT</h3>

        <p><strong>Worker:</strong> {{ alert.worker_id }}</p>

        <p>{{ alert.alert_message }}</p>

        <p><strong>Time:</strong> {{ alert.alert_time }}</p>

        <img src="/alert_image/{{ alert.id }}"
             alt="Worker safety alert image"
             onerror="this.style.display='none'">
    </div>

    {% else %}

    <div class="empty">
        <h2 style="margin-bottom:12px">✓ No Alerts Available</h2>
        <p>High-risk workplace alerts will appear here when received.</p>
    </div>

    {% endfor %}

</main>

</body>
</html>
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