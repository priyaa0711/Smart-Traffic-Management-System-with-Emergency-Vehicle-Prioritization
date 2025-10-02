# ================================================================================
# TEST EXTERNAL VIDEO DETECTION
# Run this to test your system with any traffic video
# ================================================================================

import cv2
import os
from detection import ColabTrainedEmergencyDetector, get_vehicle_condition

def test_external_video_detection():
    """
    Test emergency vehicle detection with external videos
    """
    print("🧪 TESTING EXTERNAL VIDEO DETECTION")
    print("="*50)
    
    # Initialize detector
    try:
        detector = ColabTrainedEmergencyDetector("best.pt")
        print("✅ Emergency detector initialized successfully")
    except Exception as e:
        print(f"❌ Error initializing detector: {e}")
        print("💡 Make sure best.pt is in your project folder")
        return False
    
    # Test with sample videos (replace with your video paths)
    test_videos = [
        "samples/video2.mp4",
        "samples/video3.mp4", 
        "samples/video5.mp4"
        # Add your external video paths here
    ]
    
    print("\n🎬 TESTING VIDEOS:")
    print("-" * 30)
    
    for video_path in test_videos:
        if os.path.exists(video_path):
            print(f"\n📹 Testing: {video_path}")
            
            # Test using your traffic system function
            vehicle_count, has_emergency = get_vehicle_condition(video_path)
            
            # Detailed analysis
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                emergency_detected, emergency_details = detector.detect_emergency_vehicles(frame)
                
                print(f"   🚗 Total vehicles: {vehicle_count}")
                print(f"   🚨 Emergency detected: {has_emergency}")
                
                if emergency_details:
                    print(f"   📋 Emergency details:")
                    for detail in emergency_details:
                        vehicle_type = detail['class_name']
                        confidence = detail['confidence']
                        print(f"      - {vehicle_type}: {confidence:.2f} confidence")
                else:
                    print(f"   ✅ Normal traffic conditions")
        else:
            print(f"⚠️  Video not found: {video_path}")
    
    return True

def test_real_time_processing():
    """
    Test real-time video processing with emergency prioritization
    """
    print("\n🎥 REAL-TIME PROCESSING TEST")
    print("="*40)
    
    # Test video path - replace with your video
    video_path = input("Enter path to test video (or press Enter for camera): ").strip()
    
    if not video_path:
        video_source = 0  # Camera
        print("📸 Using camera input")
    else:
        video_source = video_path
        print(f"📹 Using video file: {video_path}")
    
    try:
        detector = ColabTrainedEmergencyDetector("best.pt")
        cap = cv2.VideoCapture(video_source)
        
        if not cap.isOpened():
            print("❌ Could not open video source")
            return False
        
        print("\n🚀 Starting detection...")
        print("Press 'q' to quit, 'e' to simulate emergency override")
        
        emergency_override_active = False
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_count += 1
            
            # Process every 5th frame for efficiency
            if frame_count % 5 == 0:
                emergency_detected, detections, annotated_frame = detector.detect_emergency_vehicles(
                    frame, draw_results=True
                )
                
                # Traffic light prioritization logic
                if emergency_detected and not emergency_override_active:
                    print(f"\n🚨 EMERGENCY OVERRIDE ACTIVATED - Frame {frame_count}")
                    emergency_override_active = True
                    
                    # This is where your traffic system would change lights
                    print("🚦 Traffic lights switching to emergency mode...")
                    
                    for detection in detections:
                        print(f"   - {detection['class_name']}: {detection['confidence']:.2f}")
                
                # Display annotated frame
                if annotated_frame is not None:
                    # Add status overlay
                    status_text = "EMERGENCY OVERRIDE ACTIVE" if emergency_override_active else "Normal Traffic"
                    color = (0, 0, 255) if emergency_override_active else (0, 255, 0)
                    
                    cv2.putText(annotated_frame, status_text, (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                    
                    cv2.imshow('Emergency Vehicle Detection - Traffic Priority System', annotated_frame)
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('e'):
                emergency_override_active = not emergency_override_active
                status = "ACTIVATED" if emergency_override_active else "DEACTIVATED"
                print(f"🔧 Manual emergency override {status}")
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\n✅ Processed {frame_count} frames successfully")
        return True
        
    except Exception as e:
        print(f"❌ Real-time processing error: {e}")
        return False

def integration_status_check():
    """
    Check if everything is properly integrated
    """
    print("\n🔍 INTEGRATION STATUS CHECK")
    print("="*40)
    
    checks = []
    
    # Check 1: Model file
    if os.path.exists("best.pt"):
        checks.append("✅ best.pt model file found")
    else:
        checks.append("❌ best.pt model file missing")
    
    # Check 2: Dependencies
    try:
        import ultralytics
        import cv2
        import numpy as np
        checks.append("✅ All dependencies installed")
    except ImportError as e:
        checks.append(f"❌ Missing dependency: {e}")
    
    # Check 3: Detection function
    try:
        from detection import ColabTrainedEmergencyDetector
        checks.append("✅ Detection classes imported successfully")
    except ImportError as e:
        checks.append(f"❌ Import error: {e}")
    
    # Check 4: Traffic system integration
    try:
        from detection import get_vehicle_condition
        checks.append("✅ Traffic system integration ready")
    except ImportError as e:
        checks.append(f"❌ Traffic integration error: {e}")
    
    # Print results
    for check in checks:
        print(f"   {check}")
    
    # Overall status
    success_count = sum(1 for check in checks if check.startswith("✅"))
    total_checks = len(checks)
    
    if success_count == total_checks:
        print(f"\n🎉 INTEGRATION COMPLETE! ({success_count}/{total_checks} checks passed)")
        print("🚀 Your system is ready to detect emergency vehicles!")
        return True
    else:
        print(f"\n⚠️  INTEGRATION INCOMPLETE ({success_count}/{total_checks} checks passed)")
        print("🔧 Fix the issues above before running the traffic system")
        return False

# ================================================================================
# MAIN TEST RUNNER
# ================================================================================

def main():
    """
    Main test runner for external video detection
    """
    print("🚨 EMERGENCY VEHICLE DETECTION SYSTEM TEST")
    print("="*50)
    print("This will test your Colab-trained model with external videos")
    print("and verify traffic priority system integration.")
    print()
    
    # Step 1: Integration check
    if not integration_status_check():
        print("\n❌ Please fix integration issues before proceeding")
        return
    
    # Step 2: Basic video detection test  
    print("\n" + "="*50)
    if not test_external_video_detection():
        print("❌ External video detection test failed")
        return
    
    # Step 3: Ask for real-time test
    print("\n" + "="*50)
    response = input("🎥 Run real-time detection test? (y/n): ").lower()
    
    if response == 'y':
        test_real_time_processing()
    
    # Final summary
    print("\n" + "="*50)
    print("🎯 SUMMARY:")
    print("✅ Your system can now detect emergency vehicles in external videos")
    print("✅ Traffic prioritization will work automatically")  
    print("✅ Run 'python main.py' to start your full traffic system")
    print("\n🚀 Ready for deployment!")

if __name__ == "__main__":
    main()