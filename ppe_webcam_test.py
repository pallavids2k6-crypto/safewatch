
import cv2
from ultralytics import YOLO

# Load your trained PPE model
model = YOLO("best.pt")

# Open laptop webcam
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("Error: Webcam not found!")
    exit()

print("SAFE WATCH PPE Detection Started")
print("Press Q to quit")

while True:
    ret, frame = cap.read()

    if not ret:
        break

    # Detect PPE objects
    results = model.predict(
        source=frame,
        device="cpu",
        imgsz=640,
        conf=0.35,
        verbose=False
    )

    # Display detections
    annotated_frame = results[0].plot()

    cv2.imshow("SAFE WATCH - PPE Detection", annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
