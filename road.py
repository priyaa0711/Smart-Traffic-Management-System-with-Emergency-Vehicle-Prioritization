# ================================================================================
# UPDATED ROAD.PY - AUTOMATIC VEHICLE DETECTION FROM VIDEOS
# ================================================================================

import cv2
import threading
import time
import os
from datetime import datetime

class Road:
    """
    Enhanced Road class with automatic vehicle detection from video files
    """
    
    def __init__(self, road_id, name, capacity, video_path, detector, controller):
        """
        Initialize road with automatic vehicle detection
        
        Args:
            road_id: Unique road identifier
            name: Display name for the road
            capacity: Maximum vehicle capacity for the road
            video_path: Path to the traffic video file
            detector: Emergency vehicle detector instance
            controller: Traffic controller instance
        """
        self.road_id = road_id
        self.name = name
        self.capacity = capacity
        self.video_path = video_path
        self.detector = detector
        self.controller = controller
        
        # Traffic status
        self.current_vehicle_count = 0
        self.current_light_state = 'red'
        self.emergency_active = False
        self.emergency_start_time = None
        self.allocated_green_time = 15  # Default green time
        
        # Video processing
        self.video_capture = None
        self.video_fps = 30
        self.current_frame = None
        self.last_analysis_time = 0
        self.analysis_interval = 2.0  # Analyze every 2 seconds
        
        # Statistics
        self.detection_history = []
        self.total_detections = 0
        self.emergency_detections = 0
        
        # Initialize video capture
        self.initialize_video()
        
        print(f"🛣️  {self.name} initialized with automatic detection")

    def initialize_video(self):
        """Initialize video capture for traffic monitoring"""
        try:
            if not os.path.exists(self.video_path):
                print(f"❌ Video file not found: {self.video_path}")
                return False
            
            self.video_capture = cv2.VideoCapture(self.video_path)
            
            if not self.video_capture.isOpened():
                print(f"❌ Cannot open video file: {self.video_path}")
                return False
            
            # Get video properties
            self.video_fps = self.video_capture.get(cv2.CAP_PROP_FPS)
            frame_count = int(self.video_capture.get(cv2.CAP_PROP_FRAME_COUNT))
            
            print(f"✅ Video initialized: {self.name}")
            print(f"   📹 File: {self.video_path}")
            print(f"   🎬 FPS: {self.video_fps}, Frames: {frame_count}")
            
            return True
            
        except Exception as e:
            print(f"❌ Video initialization error for {self.name}: {e}")
            return False

    def get_current_frame(self):
        """
        Get current frame from video with looping support
        Returns the current video frame for analysis
        """
        try:
            if not self.video_capture or not self.video_capture.isOpened():
                return None
            
            ret, frame = self.video_capture.read()
            
            if not ret:
                # End of video reached, loop back to beginning
                self.video_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.video_capture.read()
                
                if not ret:
                    print(f"❌ Cannot read frame from {self.video_path}")
                    return None
            
            self.current_frame = frame
            return frame
            
        except Exception as e:
            print(f"❌ Frame reading error for {self.name}: {e}")
            return None

    def get_current_traffic_condition(self):
        """
        Analyze current traffic condition using AI detection
        Returns: (vehicle_count, has_emergency, detection_details)
        """
        try:
            current_time = time.time()
            
            # Check if it's time for analysis
            if current_time - self.last_analysis_time < self.analysis_interval:
                # Return cached results
                return (
                    self.current_vehicle_count,
                    self.emergency_active,
                    getattr(self, 'last_detection_details', [])
                )
            
            # Get current video frame
            frame = self.get_current_frame()
            if frame is None:
                return 0, False, []
            
            # Perform AI detection on the frame
            vehicle_count, emergency_detected, detection_details = self.analyze_frame(frame)
            
            # Update internal state
            self.current_vehicle_count = vehicle_count
            self.last_analysis_time = current_time
            self.last_detection_details = detection_details
            
            # Update statistics
            self.update_detection_statistics(vehicle_count, emergency_detected)
            
            print(f"📊 {self.name} Analysis: {vehicle_count} vehicles, "
                  f"Emergency: {emergency_detected}")
            
            return vehicle_count, emergency_detected, detection_details
            
        except Exception as e:
            print(f"❌ Traffic analysis error for {self.name}: {e}")
            return 0, False, []

    def analyze_frame(self, frame):
        """
        Analyze video frame for vehicle detection and emergency identification
        
        Args:
            frame: Video frame to analyze
            
        Returns:
            tuple: (vehicle_count, has_emergency, detection_details)
        """
        try:
            # Detect all vehicles in the frame
            all_vehicles = self.detector.detect_vehicles(frame)
            vehicle_count = len(all_vehicles)
            
            # Detect emergency vehicles specifically
            emergency_detected, emergency_details = self.detector.detect_emergency_vehicles(frame)
            
            # Combine detection information
            detection_info = {
                'timestamp': datetime.now(),
                'total_vehicles': vehicle_count,
                'emergency_detected': emergency_detected,
                'emergency_count': len(emergency_details) if emergency_details else 0,
                'emergency_types': [d.get('class_name', 'unknown') for d in emergency_details] if emergency_details else [],
                'all_vehicles': all_vehicles,
                'emergency_details': emergency_details
            }
            
            # Log detailed detection info
            if emergency_detected:
                emergency_types = ', '.join(set(detection_info['emergency_types']))
                print(f"🚨 {self.name}: EMERGENCY DETECTED - {emergency_types}")
                print(f"   Total vehicles: {vehicle_count}, Emergency vehicles: {len(emergency_details)}")
            
            return vehicle_count, emergency_detected, emergency_details
            
        except Exception as e:
            print(f"❌ Frame analysis error for {self.name}: {e}")
            return 0, False, []

    def update_detection_statistics(self, vehicle_count, emergency_detected):
        """Update detection statistics for this road"""
        self.total_detections += 1
        
        if emergency_detected:
            self.emergency_detections += 1
        
        # Store in history (keep last 100 detections)
        detection_record = {
            'timestamp': time.time(),
            'vehicle_count': vehicle_count,
            'emergency_detected': emergency_detected
        }
        
        self.detection_history.append(detection_record)
        
        # Keep only recent history
        if len(self.detection_history) > 100:
            self.detection_history.pop(0)

    def update_status(self, vehicle_count, has_emergency, detection_details):
        """
        Update road status with latest detection results
        
        Args:
            vehicle_count: Number of vehicles detected
            has_emergency: Boolean indicating emergency vehicle presence
            detection_details: Detailed detection information
        """
        self.current_vehicle_count = vehicle_count
        
        # Handle emergency status changes
        if has_emergency and not self.emergency_active:
            # New emergency detected
            self.emergency_active = True
            self.emergency_start_time = time.time()
            
            # Notify controller
            emergency_types = [d.get('class_name', 'emergency') for d in detection_details]
            self.controller.handle_emergency_detection(self.road_id, emergency_types)
            
        elif not has_emergency and self.emergency_active:
            # Emergency cleared
            current_time = time.time()
            if self.emergency_start_time:
                emergency_duration = current_time - self.emergency_start_time
                print(f"✅ Emergency cleared on {self.name} after {emergency_duration:.1f}s")
            
            self.emergency_active = False
            self.emergency_start_time = None
            
            # Notify controller that emergency is over
            self.controller.handle_emergency_cleared(self.road_id)

    def set_light_state(self, state, green_duration=None):
        """
        Set traffic light state for this road
        
        Args:
            state: 'red', 'yellow', or 'green'
            green_duration: Duration for green light (if applicable)
        """
        if self.current_light_state != state:
            print(f"🚦 {self.name}: Light changed {self.current_light_state} → {state}")
            
        self.current_light_state = state
        
        if green_duration is not None:
            self.allocated_green_time = green_duration

    def get_traffic_density(self):
        """
        Calculate current traffic density as a percentage of capacity
        
        Returns:
            float: Traffic density (0.0 to 1.0)
        """
        if self.capacity <= 0:
            return 0.0
        
        return min(self.current_vehicle_count / self.capacity, 1.0)

    def get_priority_score(self):
        """
        Calculate priority score for traffic optimization
        Higher score = higher priority for green light
        
        Returns:
            float: Priority score
        """
        base_score = self.current_vehicle_count
        
        # Emergency vehicles get maximum priority
        if self.emergency_active:
            return 1000 + base_score
        
        # Factor in traffic density
        density = self.get_traffic_density()
        density_bonus = density * 50  # Up to 50 points for high density
        
        # Factor in waiting time (if implemented)
        waiting_time_bonus = 0  # Could add waiting time calculation
        
        total_score = base_score + density_bonus + waiting_time_bonus
        
        return total_score

    def get_recommended_green_time(self, base_time=15):
        """
        Calculate recommended green light duration based on current traffic
        
        Args:
            base_time: Base green light duration in seconds
            
        Returns:
            int: Recommended green time in seconds
        """
        # Emergency vehicles get extended time
        if self.emergency_active:
            return 30  # 30 seconds for emergency override
        
        # Calculate based on vehicle count and density
        vehicle_factor = min(self.current_vehicle_count / 10, 2.0)  # Max 2x multiplier
        density_factor = self.get_traffic_density()
        
        # Dynamic green time calculation
        dynamic_time = base_time * (1 + vehicle_factor * 0.3 + density_factor * 0.5)
        
        # Apply constraints
        min_time = 5   # Minimum green time
        max_time = 45  # Maximum green time
        
        recommended_time = max(min_time, min(dynamic_time, max_time))
        
        return int(recommended_time)

    def get_status_summary(self):
        """
        Get comprehensive status summary for this road
        
        Returns:
            dict: Status information
        """
        return {
            'road_id': self.road_id,
            'name': self.name,
            'vehicle_count': self.current_vehicle_count,
            'capacity': self.capacity,
            'traffic_density': self.get_traffic_density(),
            'light_state': self.current_light_state,
            'emergency_active': self.emergency_active,
            'allocated_green_time': self.allocated_green_time,
            'priority_score': self.get_priority_score(),
            'recommended_green_time': self.get_recommended_green_time(),
            'total_detections': self.total_detections,
            'emergency_detections': self.emergency_detections,
            'detection_rate': (self.emergency_detections / max(self.total_detections, 1)) * 100
        }

    def save_current_frame(self, output_path=None):
        """
        Save current video frame with detections drawn
        
        Args:
            output_path: Path to save the image
        """
        try:
            if self.current_frame is None:
                frame = self.get_current_frame()
            else:
                frame = self.current_frame
            
            if frame is None:
                print(f"❌ No frame available for {self.name}")
                return False
            
            # Get detection results with annotations
            _, _, annotated_frame = self.detector.detect_emergency_vehicles(
                frame, draw_results=True
            )
            
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = f"{self.road_id}_detection_{timestamp}.jpg"
            
            cv2.imwrite(output_path, annotated_frame)
            print(f"📸 Frame saved: {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving frame for {self.name}: {e}")
            return False

    def cleanup(self):
        """Clean up video resources"""
        try:
            if self.video_capture:
                self.video_capture.release()
                print(f"🧹 Video resources cleaned up for {self.name}")
        except Exception as e:
            print(f"❌ Cleanup error for {self.name}: {e}")

    def __str__(self):
        """String representation of the road"""
        return f"Road({self.name}: {self.current_vehicle_count}/{self.capacity} vehicles, Light: {self.current_light_state})"

    def __repr__(self):
        """Detailed string representation"""
        return (f"Road(id='{self.road_id}', name='{self.name}', "
                f"vehicles={self.current_vehicle_count}, capacity={self.capacity}, "
                f"light='{self.current_light_state}', emergency={self.emergency_active})")


# ================================================================================
# ROAD MONITORING UTILITIES
# ================================================================================

class RoadManager:
    """
    Manager class for handling multiple roads
    """
    
    def __init__(self, detector, controller):
        self.detector = detector
        self.controller = controller
        self.roads = {}
        self.monitoring_active = False

    def add_road(self, road_config):
        """
        Add a new road to the monitoring system
        
        Args:
            road_config: Dictionary with road configuration
        """
        road = Road(
            road_id=road_config['id'],
            name=road_config['name'],
            capacity=road_config['capacity'],
            video_path=road_config['video_path'],
            detector=self.detector,
            controller=self.controller
        )
        
        self.roads[road.road_id] = road
        print(f"➕ Added road: {road.name}")

    def get_all_status(self):
        """Get status summary for all roads"""
        return {road_id: road.get_status_summary() 
                for road_id, road in self.roads.items()}

    def get_traffic_optimization_data(self):
        """Get data needed for traffic optimization"""
        optimization_data = {}
        
        for road_id, road in self.roads.items():
            optimization_data[road_id] = {
                'vehicle_count': road.current_vehicle_count,
                'priority_score': road.get_priority_score(),
                'recommended_green_time': road.get_recommended_green_time(),
                'traffic_density': road.get_traffic_density(),
                'emergency_active': road.emergency_active,
                'current_light': road.current_light_state
            }
        
        return optimization_data

    def cleanup_all(self):
        """Clean up all road resources"""
        for road in self.roads.values():
            road.cleanup()
        
        print("🧹 All road resources cleaned up")

# ================================================================================
# TESTING AND DEBUGGING UTILITIES
# ================================================================================

def test_road_detection(video_path, detector, duration=30):
    """
    Test road detection with a specific video file
    
    Args:
        video_path: Path to test video
        detector: Emergency detector instance
        duration: Test duration in seconds
    """
    print(f"🧪 Testing road detection with {video_path}")
    
    if not os.path.exists(video_path):
        print(f"❌ Test video not found: {video_path}")
        return
    
    # Create a test road
    from traffic_controller import TrafficController
    from database import Database
    
    db = Database()
    controller = TrafficController(db)
    
    test_road = Road(
        road_id="test_road",
        name="Test Road",
        capacity=20,
        video_path=video_path,
        detector=detector,
        controller=controller
    )
    
    print(f"🎬 Running detection test for {duration} seconds...")
    
    start_time = time.time()
    detections = []
    
    while time.time() - start_time < duration:
        vehicle_count, has_emergency, details = test_road.get_current_traffic_condition()
        
        detections.append({
            'timestamp': time.time(),
            'vehicles': vehicle_count,
            'emergency': has_emergency,
            'details': details
        })
        
        print(f"📊 Vehicles: {vehicle_count}, Emergency: {has_emergency}")
        
        if has_emergency:
            print(f"   🚨 Emergency types: {[d.get('class_name', 'unknown') for d in details]}")
        
        time.sleep(2)
    
    # Test summary
    total_detections = len(detections)
    emergency_count = sum(1 for d in detections if d['emergency'])
    avg_vehicles = sum(d['vehicles'] for d in detections) / total_detections if detections else 0
    
    print(f"\n📋 TEST SUMMARY:")
    print(f"   Total detections: {total_detections}")
    print(f"   Emergency detections: {emergency_count}")
    print(f"   Average vehicles: {avg_vehicles:.1f}")
    print(f"   Emergency rate: {(emergency_count/total_detections)*100:.1f}%")
    
    test_road.cleanup()
    return detections

if __name__ == "__main__":
    # Test road detection if run directly
    from detection import ColabTrainedEmergencyDetector
    
    detector = ColabTrainedEmergencyDetector("best.pt")
    test_video = "samples/traffic_video.mp4"
    
    if os.path.exists(test_video):
        test_road_detection(test_video, detector, duration=15)
    else:
        print("❌ Test video not found. Please add a video file to test.")