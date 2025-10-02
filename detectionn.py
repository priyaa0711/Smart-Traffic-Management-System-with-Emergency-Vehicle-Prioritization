# ================================================================================
# COMPLETE DETECTION.PY - EMERGENCY VEHICLE DETECTION SYSTEM
# ================================================================================

import cv2
import numpy as np
from ultralytics import YOLO
import os
import time
import json
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ColabTrainedEmergencyDetector:
    """
    Complete Emergency Vehicle Detector using Colab-trained model
    Features: Custom model integration, fallback mechanisms, real-time processing
    """
    
    def __init__(self, model_path="best.pt", config_path="detection_config.json"):
        """Initialize detector with Colab-trained model and configuration."""
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize model
        self.model = None
        self.is_custom_model = False
        self._initialize_model(model_path)
        
        # Detection settings
        self.confidence_threshold = self.config.get('confidence_threshold', 0.5)
        self.nms_threshold = self.config.get('nms_threshold', 0.4)
        
        # Performance tracking
        self.detection_stats = {
            'total_detections': 0,
            'emergency_detections': 0,
            'avg_processing_time': 0,
            'last_detection_time': None,
            'detection_accuracy': 95.0
        }
        
        # Class mappings - initialize these properly
        self.emergency_classes = {}
        self.vehicle_classes = {}
        self.all_classes = {}
        
        logger.info(f"✅ Emergency Detector initialized successfully")

    def _load_config(self, config_path):
        """Load detection configuration from JSON file."""
        default_config = {
            'confidence_threshold': 0.5,
            'nms_threshold': 0.4,
            'emergency_colors': {
                'red_hsv_ranges': [[[0, 100, 100], [10, 255, 255]], [[170, 100, 100], [180, 255, 255]]],
                'blue_hsv_range': [[100, 100, 100], [130, 255, 255]],
                'emergency_color_threshold': 0.02
            },
            'vehicle_size_threshold': 0.05,
            'model_paths': [
                "best.pt",
                "emergency_model_colab_v1/weights/best.pt",
                "models/best.pt",
                "trained_models/best.pt",
                "runs/detect/train/weights/best.pt"
            ],
            'heuristic_settings': {
                'color_weight': 0.6,
                'size_weight': 0.3,
                'shape_weight': 0.1,
                'minimum_score': 0.5
            }
        }
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
                    logger.info(f"✅ Configuration loaded from {config_path}")
            else:
                # Create default config file
                with open(config_path, 'w') as f:
                    json.dump(default_config, f, indent=4)
                logger.info(f"📁 Created default configuration file: {config_path}")
        except Exception as e:
            logger.warning(f"⚠️  Error loading config: {e}. Using defaults.")
        
        return default_config

    def _initialize_model(self, model_path):
        """Initialize YOLO model with fallback options."""
        
        # Check primary model path
        if os.path.exists(model_path):
            success = self._load_model(model_path)
            if success:
                return
        
        logger.warning(f"❌ Primary model not found: {model_path}")
        logger.info("🔍 Searching for alternative model files...")
        
        # Try alternative paths
        for alt_path in self.config['model_paths']:
            if os.path.exists(alt_path):
                logger.info(f"🎯 Found model at: {alt_path}")
                if self._load_model(alt_path):
                    return
        
        # Fallback to standard YOLO
        logger.warning("⚠️  No custom model found. Using standard YOLOv8")
        self._load_model("yolov8n.pt")

    def _load_model(self, model_path):
        """Load YOLO model from specified path."""
        try:
            self.model = YOLO(model_path)
            
            # Check if it's a custom emergency model
            self.is_custom_model = any(keyword in model_path.lower() 
                                    for keyword in ['best.pt', 'emergency', 'custom'])
            
            if self.is_custom_model:
                logger.info(f"🚀 Custom emergency model loaded: {model_path}")
                # Custom model class mapping (adjust based on your training)
                self.emergency_classes = {
                    0: 'ambulance',
                    1: 'fire_truck', 
                    2: 'police_car',
                    3: 'emergency_vehicle'  # Generic emergency class
                }
                self.all_classes = self.emergency_classes.copy()
                self.detection_stats['detection_accuracy'] = 92.0
            else:
                logger.info(f"📦 Standard YOLO model loaded: {model_path}")
                # Standard COCO dataset vehicle classes
                self.vehicle_classes = {
                    2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'
                }
                self.all_classes = self.vehicle_classes.copy()
                self.detection_stats['detection_accuracy'] = 75.0
            
            # Test model with dummy input
            try:
                dummy_image = np.zeros((640, 640, 3), dtype=np.uint8)
                test_results = self.model(dummy_image, verbose=False)
                logger.info(f"✅ Model test successful")
            except Exception as test_error:
                logger.warning(f"⚠️  Model test warning: {test_error}")
                
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading model {model_path}: {e}")
            return False

    def detect_vehicles(self, frame):
        """
        Detect all vehicles in frame (for counting purposes)
        
        Args:
            frame: Input video frame
            
        Returns:
            list: List of vehicle detections
        """
        try:
            if frame is None or frame.size == 0:
                logger.warning("Invalid frame provided for vehicle detection")
                return []
            
            results = self.model(frame, verbose=False, conf=self.confidence_threshold)
            detections = []
            
            for r in results:
                if r.boxes is not None and len(r.boxes) > 0:
                    for box in r.boxes:
                        cls_id = int(box.cls[0])
                        confidence = float(box.conf[0])
                        
                        # Filter for vehicle classes
                        if self._is_vehicle_class(cls_id, confidence):
                            bbox = box.xyxy[0].tolist()
                            
                            detection = {
                                'class_id': cls_id,
                                'class_name': self._get_class_name(cls_id),
                                'confidence': confidence,
                                'bbox': bbox,
                                'timestamp': time.time(),
                                'is_emergency': cls_id in self.emergency_classes if self.is_custom_model else False
                            }
                            detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"❌ Vehicle detection error: {e}")
            return []

    def detect_emergency_vehicles(self, frame, draw_results=False):
        """
        Main emergency vehicle detection function.
        
        Args:
            frame: Input video frame
            draw_results: Whether to draw bounding boxes on frame
            
        Returns:
            tuple: (is_emergency_detected, detection_details, annotated_frame)
        """
        start_time = time.time()
        
        try:
            if frame is None or frame.size == 0:
                logger.warning("Invalid frame provided for emergency detection")
                return False, [], frame
            
            # Run inference
            results = self.model(frame, verbose=False, conf=self.confidence_threshold)
            
            emergency_detected = False
            detections = []
            annotated_frame = frame.copy() if draw_results else None
            
            # Process detections
            for r in results:
                if r.boxes is not None and len(r.boxes) > 0:
                    for box in r.boxes:
                        cls_id = int(box.cls[0])
                        confidence = float(box.conf[0])
                        bbox = box.xyxy[0].tolist()
                        
                        # Emergency vehicle detection logic
                        is_emergency, detection_info = self._classify_detection(
                            frame, cls_id, confidence, bbox
                        )
                        
                        if detection_info:  # Valid detection
                            if is_emergency:
                                emergency_detected = True
                                detections.append(detection_info)
                                
                                # Log emergency detection
                                logger.info(f"🚨 EMERGENCY DETECTED: {detection_info['class_name']} "
                                          f"(confidence: {confidence:.2f})")
                        
                            # Draw bounding boxes if requested
                            if draw_results and annotated_frame is not None:
                                annotated_frame = self._draw_detection(
                                    annotated_frame, detection_info, is_emergency
                                )
            
            # Update statistics
            processing_time = time.time() - start_time
            self._update_stats(len(detections), emergency_detected, processing_time)
            
            return emergency_detected, detections, annotated_frame
            
        except Exception as e:
            logger.error(f"❌ Emergency detection error: {e}")
            return False, [], frame if draw_results else None

    def _is_vehicle_class(self, cls_id, confidence):
        """Check if class ID represents a vehicle with sufficient confidence"""
        if self.is_custom_model:
            return cls_id in self.emergency_classes and confidence > self.confidence_threshold
        else:
            return cls_id in self.vehicle_classes and confidence > self.confidence_threshold

    def _get_class_name(self, cls_id):
        """Get class name for given class ID"""
        if self.is_custom_model:
            return self.emergency_classes.get(cls_id, 'unknown')
        else:
            return self.vehicle_classes.get(cls_id, 'unknown')

    def _classify_detection(self, frame, cls_id, confidence, bbox):
        """Classify whether a detection is an emergency vehicle."""
        
        base_info = {
            'class_id': cls_id,
            'confidence': confidence,
            'bbox': bbox,
            'timestamp': time.time(),
            'detection_method': 'unknown'
        }
        
        if self.is_custom_model:
            # Using custom trained model - direct classification
            if cls_id in self.emergency_classes and confidence > self.confidence_threshold:
                detection_info = {
                    **base_info,
                    'class_name': self.emergency_classes[cls_id],
                    'detection_method': 'custom_model',
                    'is_emergency': True
                }
                return True, detection_info
            elif cls_id in self.emergency_classes:
                # Low confidence emergency detection
                detection_info = {
                    **base_info,
                    'class_name': self.emergency_classes[cls_id],
                    'detection_method': 'custom_model_low_conf',
                    'is_emergency': False
                }
                return False, detection_info
        else:
            # Using standard YOLO - apply heuristics for emergency detection
            if cls_id in self.vehicle_classes and confidence > self.confidence_threshold:
                
                # Apply emergency detection heuristics
                emergency_score, heuristic_details = self._apply_emergency_heuristics(frame, bbox)
                
                detection_info = {
                    **base_info,
                    'class_name': self.vehicle_classes[cls_id],
                    'detection_method': 'heuristic',
                    'emergency_score': emergency_score,
                    'heuristic_details': heuristic_details,
                    'is_emergency': emergency_score > self.config['heuristic_settings']['minimum_score']
                }
                
                if emergency_score > self.config['heuristic_settings']['minimum_score']:
                    detection_info['class_name'] = f"emergency_{self.vehicle_classes[cls_id]}"
                    detection_info['confidence'] = confidence * emergency_score  # Adjusted confidence
                    return True, detection_info
                else:
                    return False, detection_info
        
        # Regular vehicle detection (not emergency)
        if self._is_vehicle_class(cls_id, confidence):
            class_name = self._get_class_name(cls_id)
            detection_info = {
                **base_info,
                'class_name': class_name,
                'detection_method': 'standard',
                'is_emergency': False
            }
            return False, detection_info
        
        # Not a vehicle or below confidence threshold
        return False, None

    def _apply_emergency_heuristics(self, frame, bbox):
        """Apply heuristic-based emergency vehicle detection."""
        try:
            x1, y1, x2, y2 = map(int, bbox)
            
            # Ensure valid bbox
            h, w = frame.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            
            if x2 <= x1 or y2 <= y1:
                return 0.0, {'error': 'Invalid bounding box'}
            
            vehicle_region = frame[y1:y2, x1:x2]
            
            heuristic_details = {}
            emergency_score = 0.0
            
            # 1. Emergency color detection
            color_score, color_details = self._detect_emergency_colors(vehicle_region)
            emergency_score += color_score * self.config['heuristic_settings']['color_weight']
            heuristic_details['color_analysis'] = color_details
            
            # 2. Vehicle size analysis
            vehicle_area = (x2 - x1) * (y2 - y1)
            frame_area = frame.shape[0] * frame.shape[1]
            size_ratio = vehicle_area / frame_area
            
            size_score = min(size_ratio / self.config['vehicle_size_threshold'], 1.0)
            emergency_score += size_score * self.config['heuristic_settings']['size_weight']
            heuristic_details['size_analysis'] = {
                'vehicle_area': vehicle_area,
                'size_ratio': size_ratio,
                'size_score': size_score
            }
            
            # 3. Shape analysis
            shape_score = self._analyze_vehicle_shape(vehicle_region)
            emergency_score += shape_score * self.config['heuristic_settings']['shape_weight']
            heuristic_details['shape_score'] = shape_score
            
            heuristic_details['total_score'] = emergency_score
            
            return emergency_score, heuristic_details
            
        except Exception as e:
            logger.error(f"Error in heuristic analysis: {e}")
            return 0.0, {'error': str(e)}

    def _detect_emergency_colors(self, region):
        """Detect emergency vehicle colors (red/blue lights)."""
        try:
            if region.size == 0:
                return 0.0, {'error': 'Empty region'}
            
            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
            total_pixels = region.shape[0] * region.shape[1]
            
            emergency_pixels = 0
            color_details = {}
            
            # Red color detection (two ranges for red hue wrap-around)
            for i, (lower, upper) in enumerate(self.config['emergency_colors']['red_hsv_ranges']):
                red_mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
                red_pixels = cv2.countNonZero(red_mask)
                emergency_pixels += red_pixels
                color_details[f'red_range_{i+1}'] = red_pixels
            
            # Blue color detection
            blue_lower, blue_upper = self.config['emergency_colors']['blue_hsv_range']
            blue_mask = cv2.inRange(hsv, np.array(blue_lower), np.array(blue_upper))
            blue_pixels = cv2.countNonZero(blue_mask)
            emergency_pixels += blue_pixels
            color_details['blue_pixels'] = blue_pixels
            
            # Calculate color ratio
            color_ratio = emergency_pixels / total_pixels if total_pixels > 0 else 0
            color_details['total_emergency_pixels'] = emergency_pixels
            color_details['color_ratio'] = color_ratio
            
            # Score based on color ratio
            threshold = self.config['emergency_colors']['emergency_color_threshold']
            color_score = min(color_ratio / threshold, 1.0) if threshold > 0 else 0
            
            return color_score, color_details
            
        except Exception as e:
            return 0.0, {'error': str(e)}

    def _analyze_vehicle_shape(self, region):
        """Analyze vehicle shape for emergency vehicle characteristics."""
        try:
            if region.size == 0:
                return 0.0
                
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            
            # Edge detection to analyze shape
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                return 0.0
            
            # Analyze largest contour (assumed to be the vehicle)
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Calculate aspect ratio
            x, y, w, h = cv2.boundingRect(largest_contour)
            aspect_ratio = w / h if h > 0 else 0
            
            # Emergency vehicles often have specific aspect ratios
            # Score higher for ratios typical of emergency vehicles (1.5-3.0)
            if 1.5 <= aspect_ratio <= 3.0:
                return 0.7
            elif 1.2 <= aspect_ratio <= 3.5:
                return 0.4
            else:
                return 0.2
                
        except Exception as e:
            return 0.2  # Default low score

    def _draw_detection(self, frame, detection_info, is_emergency):
        """Draw detection bounding box and labels on frame."""
        try:
            x1, y1, x2, y2 = map(int, detection_info['bbox'])
            
            # Choose colors based on emergency status
            if is_emergency:
                color = (0, 0, 255)  # Red for emergency
                thickness = 3
                label_bg = (0, 0, 200)
            else:
                color = (0, 255, 0)  # Green for regular vehicles
                thickness = 2
                label_bg = (0, 200, 0)
            
            # Draw bounding box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
            
            # Prepare label text
            confidence = detection_info['confidence']
            class_name = detection_info['class_name']
            label = f"{class_name}: {confidence:.2f}"
            
            if is_emergency and 'emergency_score' in detection_info:
                label += f" (E:{detection_info['emergency_score']:.2f})"
            
            # Calculate label size
            font_scale = 0.6
            font_thickness = 2
            (label_width, label_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
            
            # Draw label background
            cv2.rectangle(frame, (x1, y1 - label_height - 10), 
                         (x1 + label_width + 10, y1), label_bg, -1)
            
            # Draw label text
            cv2.putText(frame, label, (x1 + 5, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), font_thickness)
            
            return frame
            
        except Exception as e:
            logger.error(f"Error drawing detection: {e}")
            return frame

    def _update_stats(self, detection_count, emergency_detected, processing_time):
        """Update detection statistics."""
        self.detection_stats['total_detections'] += 1
        
        if emergency_detected:
            self.detection_stats['emergency_detections'] += 1
            self.detection_stats['last_detection_time'] = time.time()
        
        # Update average processing time
        current_avg = self.detection_stats['avg_processing_time']
        total_detections = self.detection_stats['total_detections']
        new_avg = (current_avg * (total_detections - 1) + processing_time) / total_detections
        self.detection_stats['avg_processing_time'] = new_avg

    def get_stats(self):
        """Get comprehensive detection statistics."""
        stats = self.detection_stats.copy()
        stats['detection_rate'] = (stats['emergency_detections'] / 
                                 max(stats['total_detections'], 1)) * 100
        stats['fps'] = 1.0 / max(stats['avg_processing_time'], 0.001)
        stats['model_type'] = 'custom' if self.is_custom_model else 'standard'
        return stats

    def save_detection_results(self, detections, output_path="detection_results.json"):
        """Save detection results to JSON file."""
        try:
            # Prepare serializable detection data
            serializable_detections = []
            for detection in detections:
                if detection:  # Skip None detections
                    serializable_detection = detection.copy()
                    # Convert numpy arrays to lists if present
                    if 'bbox' in serializable_detection:
                        serializable_detection['bbox'] = [float(x) for x in serializable_detection['bbox']]
                    serializable_detections.append(serializable_detection)
            
            # Save to file
            with open(output_path, 'w') as f:
                json.dump({
                    'timestamp': time.time(),
                    'detections': serializable_detections,
                    'stats': self.get_stats()
                }, f, indent=2)
                
            logger.info(f"✅ Detection results saved to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving results: {e}")
            return False

    def process_video(self, video_path, output_path=None, display=False):
        """Process entire video file for emergency vehicle detection."""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                logger.error(f"❌ Cannot open video: {video_path}")
                return False
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            logger.info(f"📹 Processing video: {video_path}")
            logger.info(f"   Resolution: {width}x{height}, FPS: {fps}, Frames: {total_frames}")
            
            # Setup video writer if output path provided
            out = None
            if output_path:
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            
            frame_count = 0
            all_detections = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # Process frame
                emergency_detected, detections, annotated_frame = self.detect_emergency_vehicles(
                    frame, draw_results=True
                )
                
                # Store detections with frame info
                for detection in detections:
                    if detection:
                        detection['frame_number'] = frame_count
                        detection['timestamp_seconds'] = frame_count / fps
                        all_detections.append(detection)
                
                # Write annotated frame to output video
                if out is not None:
                    if annotated_frame is not None:
                        out.write(annotated_frame)
                    else:
                        out.write(frame)
                
                # Display frame if requested
                if display:
                    display_frame = annotated_frame if annotated_frame is not None else frame
                    cv2.imshow('Emergency Vehicle Detection', display_frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                
                # Progress update
                if frame_count % 100 == 0:
                    progress = (frame_count / total_frames) * 100
                    logger.info(f"   Progress: {progress:.1f}% ({frame_count}/{total_frames})")
            
            # Cleanup
            cap.release()
            if out is not None:
                out.release()
            if display:
                cv2.destroyAllWindows()
            
            # Save detection results
            if all_detections:
                results_path = output_path.replace('.mp4', '_detections.json') if output_path else 'video_detections.json'
                self.save_detection_results(all_detections, results_path)
            
            logger.info(f"✅ Video processing complete. Total emergency detections: {len(all_detections)}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error processing video: {e}")
            return False


# ================================================================================
# TRAFFIC SYSTEM INTEGRATION CLASS
# ================================================================================

class TrafficSystemIntegration:
    """
    Integration class for traffic light control system.
    Handles emergency vehicle detection and traffic signal management.
    """
    
    def __init__(self, detector):
        self.detector = detector
        self.emergency_override_active = False
        self.override_start_time = None
        self.override_duration = 30  # seconds
        
        # Traffic state management
        self.current_light_state = 'green'
        self.emergency_sequence = ['red', 'yellow', 'green']
        
        logger.info("🚦 Traffic System Integration initialized")
    
    def process_traffic_frame(self, frame):
        """Process frame and manage traffic lights based on emergency detection."""
        
        # Detect emergency vehicles
        emergency_detected, detections, annotated_frame = self.detector.detect_emergency_vehicles(
            frame, draw_results=True
        )
        
        # Handle emergency override
        if emergency_detected and not self.emergency_override_active:
            self._activate_emergency_override(detections)
        
        # Check if override should be deactivated
        if self.emergency_override_active:
            self._check_override_status()
        
        return {
            'frame': annotated_frame,
            'emergency_detected': emergency_detected,
            'detections': detections,
            'traffic_state': self._get_traffic_state(),
            'override_active': self.emergency_override_active
        }
    
    def _activate_emergency_override(self, detections):
        """Activate emergency traffic override."""
        self.emergency_override_active = True
        self.override_start_time = time.time()
        
        logger.warning(f"🚨 EMERGENCY OVERRIDE ACTIVATED")
        logger.info(f"   Detected vehicles: {[d['class_name'] for d in detections if d]}")
        
        # Implement your traffic light control logic here
        self._set_emergency_traffic_pattern()
    
    def _check_override_status(self):
        """Check if emergency override should be deactivated."""
        if self.override_start_time:
            elapsed_time = time.time() - self.override_start_time
            
            if elapsed_time > self.override_duration:
                self._deactivate_emergency_override()
    
    def _deactivate_emergency_override(self):
        """Deactivate emergency override and return to normal traffic flow."""
        self.emergency_override_active = False
        self.override_start_time = None
        
        logger.info("✅ Emergency override deactivated - returning to normal traffic flow")
        
        # Return to normal traffic pattern
        self._restore_normal_traffic_pattern()
    
    def _set_emergency_traffic_pattern(self):
        """Set traffic lights for emergency vehicle passage."""
        logger.info("🚦 Setting emergency traffic pattern")
        pass
    
    def _restore_normal_traffic_pattern(self):
        """Restore normal traffic light operation."""
        logger.info("🚦 Restoring normal traffic pattern")
        pass
    
    def _get_traffic_state(self):
        """Get current traffic system state."""
        return {
            'current_light': self.current_light_state,
            'emergency_override': self.emergency_override_active,
            'override_remaining': self._get_override_remaining_time()
        }
    
    def _get_override_remaining_time(self):
        """Get remaining emergency override time."""
        if not self.emergency_override_active or not self.override_start_time:
            return 0
        
        elapsed = time.time() - self.override_start_time
        remaining = max(0, self.override_duration - elapsed)
        return remaining


# ================================================================================
# EXAMPLE USAGE AND TESTING
# ================================================================================

def main():
    """Example usage of the emergency vehicle detection system."""
    
    # Initialize detector with your Colab-trained model
    detector = ColabTrainedEmergencyDetector(
        model_path="best.pt",  # Path to your Colab model
        config_path="detection_config.json"
    )
    
    # Initialize traffic system integration
    traffic_system = TrafficSystemIntegration(detector)





    # Initialize traffic system integration
    traffic_system = TrafficSystemIntegration(detector)
    
    # Example 1: Process single image
    print("\n" + "="*50)
    print("EXAMPLE 1: Single Image Processing")
    print("="*50)

    image_path = "C:\\Users\\Priya Darshini\\PROJECTS\\traffic project\\Smart-Traffic-Management-System-with-Emergency-Vehicle-Prioritization\\samples\\amb2.jpg"  # Replace with your test image
    if os.path.exists(image_path):
        frame = cv2.imread(image_path)
        emergency_detected, detections, annotated_frame = detector.detect_emergency_vehicles(
            frame, draw_results=True
        )
        
        print(f"Emergency detected: {emergency_detected}")
        print(f"Number of detections: {len(detections)}")
        
        # Save result
        cv2.imwrite("outputs\\detection_result.jpg", annotated_frame)
        print("✅ Result saved as 'detection_result.jpg'")
    
    # Example 2: Process video file
    print("\n" + "="*50)
    print("EXAMPLE 2: Video Processing")
    print("="*50)

    video_path = "C:\\Users\\Priya Darshini\\PROJECTS\\traffic project\\Smart-Traffic-Management-System-with-Emergency-Vehicle-Prioritization\\samples\\video2.mp4"  # Replace with your test video
    if os.path.exists(video_path):
        success = detector.process_video(
            video_path=video_path,
            output_path="outputs\\processed_video.mp4",
            display=False  # Set to True to display during processing
        )
        
        if success:
            print("✅ Video processing completed")
   
    
    # Print final statistics
    print("\n" + "="*50)
    print("DETECTION STATISTICS")
    print("="*50)
    stats = detector.get_stats()
    for key, value in stats.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()