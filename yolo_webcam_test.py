
import cv2
from ultralytics import YOLO

# STEP 1: Load the YOLOv8 Nano model
print("Loading YOLOv8 model...")

model = YOLO("yolov8n.pt")

print("YOLOv8 model loaded successfully!")

# STEP 2: Open the webcam
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("ERROR: Cannot access webcam!")
    exit()

print("Webcam connected!")
print("Press Q to close the program.")

# STEP 3: Read webcam frames continuously
while True:

    ret, frame = cap.read()

    if not ret:
        print("Cannot read webcam frame!")
        break

    # STEP 4: Detect objects using YOLOv8
    results = model.predict(
        source=frame,
        device="cpu",
        imgsz=640,
        conf=0.35,
        verbose=False
    )

    # STEP 5: Draw detection boxes
    annotated_frame = results[0].plot()

    # STEP 6: Display the detection result
    cv2.imshow(
        "SAFEWATCH - YOLOv8 Object Detection",
        annotated_frame
    )

    # STEP 7: Exit when Q is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# STEP 8: Release resources
cap.release()
cv2.destroyAllWindows()

print("SAFEWATCH detection stopped!")
