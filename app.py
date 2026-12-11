
from flask import Flask, render_template
import sqlite3

app = Flask(__name__)

def get_records():
    connection = sqlite3.connect("safewatch.db")
    connection.row_factory = sqlite3.Row

    records = connection.execute("""
        SELECT * FROM safety_records
        ORDER BY detection_time DESC
    """).fetchall()

    connection.close()
    return records


@app.route("/")
def dashboard():
    records = get_records()

    total_records = len(records)

    high_risk = sum(
        1 for r in records if r["status"] == "HIGH RISK"
    )

    compliant = sum(
        1 for r in records if r["status"] == "COMPLIANT"
    )

    non_compliant = sum(
        1 for r in records if r["status"] == "NON-COMPLIANT"
    )

    return render_template(
        "dashboard.html",
        records=records,
        total_records=total_records,
        high_risk=high_risk,
        compliant=compliant,
        non_compliant=non_compliant
    )


if __name__ == "__main__":
    app.run(debug=True)
