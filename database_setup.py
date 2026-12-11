
import sqlite3

# Connect to the SAFE WATCH database
connection = sqlite3.connect("safewatch.db")

# Create a cursor
cursor = connection.cursor()

# Create worker safety records table
cursor.execute("""
CREATE TABLE IF NOT EXISTS safety_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker_id TEXT,
    safety_score INTEGER,
    status TEXT,
    missing_ppe TEXT,
    detection_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Create safety alerts table
cursor.execute("""
CREATE TABLE IF NOT EXISTS safety_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker_id TEXT,
    alert_message TEXT,
    alert_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")


# Save changes
connection.commit()

# Close database connection
connection.close()

print("SAFE WATCH database created successfully!")
print("Safety records table is ready.")
