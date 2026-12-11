
import cv2
from ultralytics import YOLO
from collections import deque
import sqlite3
import time

worker_history = {}
# Connect to SAFE WATCH database
connection = sqlite3.connect("safewatch.db")
cursor = connection.cursor()

# Save records at 5-second intervals
last_saved = {}
last_alerted = {}

# Load the trained PPE detection model
model = YOLO("best.pt")

# Open webcam
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("Error: Webcam not found!")
    exit()

# PPE class names from the dataset
PPE_CLASSES = {
    0: "Face Mask",
    2: "Safety Gloves",
    3: "Safety Harness",
    4: "Safety Helmet",
    5: "Safety Shoes",
    6: "Safety Vest"
}

# PPE importance weights
weights = {
    "Safety Helmet": 30,
    "Safety Vest": 25,
    "Safety Gloves": 15,
    "Face Mask": 10,
    "Safety Shoes": 10,
    "Safety Harness": 10
}

PERSON_ID = 1

print("SAFE WATCH - Worker PPE Monitoring Started")
print("Press Q to quit")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Cannot read webcam frame")
        break

    results = model.predict(
        source=frame,
        device="cpu",
        imgsz=640,
        conf=0.75,
        verbose=False
    )

    persons = []
    ppe_detections = []

    # Read detected objects
    for box in results[0].boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])

        x1, y1, x2, y2 = map(int, box.xyxy[0])

        
        if class_id == PERSON_ID:
            # Calculate detected object dimensions
            width = x2 - x1
            height = y2 - y1

            # Ignore very small person detections
            if width >= 120 and height >= 200:
                persons.append((x1, y1, x2, y2))

        elif class_id in PPE_CLASSES:
            ppe_detections.append(
                (class_id, x1, y1, x2, y2, confidence)
            )


    # Associate PPE with workers
    for index, person in enumerate(persons):
        px1, py1, px2, py2 = person

        worker_ppe = set()

        for detection in ppe_detections:
            class_id, x1, y1, x2, y2, confidence = detection

            # Find the centre of the PPE detection
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            # Check whether PPE centre is inside worker box
            if px1 <= center_x <= px2 and py1 <= center_y <= py2:
                worker_ppe.add(PPE_CLASSES[class_id])

        # Calculate safety score
        score = 0

        for item, weight in weights.items():
            if item in worker_ppe:
                score += weight

        # Find missing PPE
        missing_ppe = [
            item for item in weights
            if item not in worker_ppe
        ]

        
        # Determine raw safety status
        if "Safety Helmet" in missing_ppe or "Safety Vest" in missing_ppe:
            raw_status = "HIGH RISK"
        elif score == 100:
            raw_status = "COMPLIANT"
        else:
            raw_status = "NON-COMPLIANT"

        # Store the last 5 status results for each worker
        worker_id = index + 1

        if worker_id not in worker_history:
            worker_history[worker_id] = deque(maxlen=5)

        worker_history[worker_id].append(raw_status)

        # Confirm HIGH RISK only if it appears in 3 of 5 frames
        high_risk_count = worker_history[worker_id].count("HIGH RISK")

        if high_risk_count >= 3:
            status = "HIGH RISK"
            status_color = (0, 0, 255)
        elif raw_status == "COMPLIANT":
            status = "COMPLIANT"
            status_color = (0, 255, 0)
        else:
            status = "NON-COMPLIANT"
            status_color = (0, 165, 255)

        # Save worker safety record in database
        current_time = time.time()

        if current_time - last_saved.get(worker_id, 0) >= 5:

            cursor.execute("""
                INSERT INTO safety_records
                (worker_id, safety_score, status, missing_ppe)
                VALUES (?, ?, ?, ?)
            """, (
                f"Worker {worker_id}",
                score,
                status,
                ", ".join(missing_ppe)
            ))

            connection.commit()
            last_saved[worker_id] = current_time

        # Generate automatic HIGH RISK alert
        if status == "HIGH RISK":

            # Avoid repeated alerts within 30 seconds
            if current_time - last_alerted.get(worker_id, 0) >= 30:

                alert_message = (
                    f"Worker {worker_id} is at HIGH RISK! "
                    f"Missing PPE: {', '.join(missing_ppe)}"
                )

                cursor.execute("""
                    INSERT INTO safety_alerts
                    (worker_id, alert_message)
                    VALUES (?, ?)
                """, (
                    f"Worker {worker_id}",
                    alert_message
                ))

                connection.commit()

                last_alerted[worker_id] = current_time

                print("HIGH RISK ALERT:", alert_message)



        # Draw worker bounding box
        cv2.rectangle(
            frame,
            (px1, py1),
            (px2, py2),
            status_color,
            2
        )

        
        # Display worker number
        cv2.putText(
            frame,
            f"Worker {index + 1}",
            (px1, max(25, py1 - 65)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            status_color,
            2
        )

        # Display safety score
        cv2.putText(
            frame,
            f"Score: {score}/100",
            (px1, max(45, py1 - 40)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            status_color,
            2
        )

        # Display worker status
        cv2.putText(
            frame,
            status,
            (px1, max(65, py1 - 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            status_color,
            2
        )


    # Display webcam output
    cv2.imshow("SAFE WATCH - Worker PPE Association", frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
connection.close()
