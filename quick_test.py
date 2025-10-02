import cv2
import os
from detection import ColabTrainedEmergencyDetector

# Test video
video_path = "samples/video2.mp4"
print(f"Testing: {video_path}")
print(f"Exists: {os.path.exists(video_path)}")

if os.path.exists(video_path):
    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    
    if ret:
        print(f"Frame shape: {frame.shape}")
        
        # Test detection
        detector = ColabTrainedEmergencyDetector("best.pt")
        vehicles = detector.detect_vehicles(frame)
        print(f"Vehicles detected: {len(vehicles)}")
    else:
        print("Cannot read frame")
    
    cap.release()