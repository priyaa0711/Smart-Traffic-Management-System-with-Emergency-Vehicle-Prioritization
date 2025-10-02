import os
from ultralytics import YOLO
import cv2

# Load the YOLOv11n model
model = YOLO("yolo11n.pt")

# Print model information
print("\n✅ Model Summary:")
model.info()

# Run detection on your test image
try:
    test_image = "samples/traffic_video.mp4"
    results = model(test_image, show=True)

    # Make sure output folder exists
    os.makedirs("outputs", exist_ok=True)

    # Save each detection result
    for i, r in enumerate(results):
        output_path = f"outputs/result_{i}.jpg"
        cv2.imwrite(output_path, r.plot())   # plot() gives annotated image
        print(f"✅ Saved detection: {output_path}")

    print("\n✅ Detection complete. Results saved in 'outputs' folder.")
except Exception as e:
    print("\n⚠️ Could not run detection. Error:", e)
