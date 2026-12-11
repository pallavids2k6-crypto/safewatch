
import cv2

# Step 1: Connect to the default webcam
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# Step 2: Check camera connection
if not cap.isOpened():
    print("ERROR: Webcam not detected!")
    exit()

print("SAFEWATCH: Webcam connected successfully!")

# Step 3: Set camera resolution
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Step 4: Capture live video
while True:

    ret, frame = cap.read()

    if not ret:
        print("ERROR: Cannot capture frame!")
        break

    # Step 5: Display live video
    cv2.imshow("SAFEWATCH - Live Webcam", frame)

    # Step 6: Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Step 7: Close camera
cap.release()
cv2.destroyAllWindows()

print("SAFEWATCH: Webcam closed!")
