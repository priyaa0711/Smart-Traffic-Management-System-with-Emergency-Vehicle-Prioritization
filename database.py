# ================================================================================
# UPDATED DATABASE.PY - ENHANCED ANALYTICS & EMERGENCY TRACKING
# ================================================================================

import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import threading

class Database:
    """
    Enhanced Database class for traffic management system
    Handles traffic data, emergency events, and system analytics
    """
    
    def __init__(self, db_path="traffic_management.db"):
        self.db_path = db_path
        self.connection_lock = threading.Lock()
        
        # Initialize database
        self.init_database()
        print(f"💾 Database initialized: {db_path}")

    def init_database(self):
        """Initialize database tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Traffic data table (enhanced)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS traffic_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    road_id TEXT NOT NULL,
                    road_name TEXT,
                    vehicle_count INTEGER NOT NULL,
                    traffic_density REAL DEFAULT 0.0,
                    has_emergency BOOLEAN NOT NULL DEFAULT 0,
                    light_state TEXT NOT NULL,
                    green_duration INTEGER DEFAULT 0,
                    detection_details TEXT,
                    priority_score REAL DEFAULT 0.0
                )
            """)
            
            # Emergency events table (enhanced)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS emergency_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    road_id TEXT NOT NULL,
                    road_name TEXT,
                    vehicle_type TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    response_time REAL,
                    override_duration REAL,
                    detection_method TEXT DEFAULT 'ai_model',
                    status TEXT DEFAULT 'active',
                    cleared_timestamp TEXT
                )
            """)
            
            # Traffic light changes table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS light_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    road_id TEXT NOT NULL,
                    road_name TEXT,
                    previous_state TEXT NOT NULL,
                    new_state TEXT NOT NULL,
                    change_reason TEXT DEFAULT 'normal_cycle',
                    emergency_override BOOLEAN DEFAULT 0
                )
            """)
            
            # System statistics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    total_vehicles INTEGER DEFAULT 0,
                    total_emergencies INTEGER DEFAULT 0,
                    total_cycles INTEGER DEFAULT 0,
                    avg_response_time REAL DEFAULT 0.0,
                    system_uptime REAL DEFAULT 0.0,
                    detection_accuracy REAL DEFAULT 0.0,
                    statistics_json TEXT
                )
            """)
            
            # Optimization history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS optimization_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    road_id TEXT NOT NULL,
                    vehicle_count INTEGER,
                    allocated_green_time INTEGER,
                    priority_score REAL,
                    optimization_reason TEXT,
                    efficiency_score REAL DEFAULT 0.0
                )
            """)
            
            # Create indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_traffic_timestamp ON traffic_data(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_traffic_road_id ON traffic_data(road_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_emergency_timestamp ON emergency_events(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_emergency_road_id ON emergency_events(road_id)")
            
            conn.commit()
            print("✅ Database tables initialized successfully")

    def get_connection(self):
        """Get thread-safe database connection"""
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def log_traffic_data(self, road_id: str, vehicle_count: int, has_emergency: bool, 
                        light_state: str, road_name: str = None, traffic_density: float = 0.0,
                        green_duration: int = 0, detection_details: List[Dict] = None,
                        priority_score: float = 0.0):
        """
        Log traffic data with enhanced information
        
        Args:
            road_id: Road identifier
            vehicle_count: Number of vehicles detected
            has_emergency: Emergency vehicle presence
            light_state: Current traffic light state
            road_name: Display name of the road
            traffic_density: Traffic density percentage
            green_duration: Duration of green light
            detection_details: Detailed detection information
            priority_score: Road priority score
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Serialize detection details
                    details_json = json.dumps(detection_details) if detection_details else None
                    
                    cursor.execute("""
                        INSERT INTO traffic_data 
                        (timestamp, road_id, road_name, vehicle_count, traffic_density, 
                         has_emergency, light_state, green_duration, detection_details, priority_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        datetime.now().isoformat(),
                        road_id,
                        road_name,
                        vehicle_count,
                        traffic_density,
                        has_emergency,
                        light_state,
                        green_duration,
                        details_json,
                        priority_score
                    ))
                    
                    conn.commit()
                    
            except Exception as e:
                print(f"❌ Error logging traffic data: {e}")

    def log_emergency_event(self, road_id: str, vehicle_type: str, confidence: float,
                           timestamp: datetime = None, road_name: str = None,
                           detection_method: str = 'ai_model'):
        """
        Log emergency vehicle detection event
        
        Args:
            road_id: Road where emergency was detected
            vehicle_type: Type of emergency vehicle
            confidence: Detection confidence score
            timestamp: Event timestamp (defaults to now)
            road_name: Display name of the road
            detection_method: Method used for detection
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    event_timestamp = timestamp or datetime.now()
                    
                    cursor.execute("""
                        INSERT INTO emergency_events 
                        (timestamp, road_id, road_name, vehicle_type, confidence, 
                         detection_method, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        event_timestamp.isoformat(),
                        road_id,
                        road_name,
                        vehicle_type,
                        confidence,
                        detection_method,
                        'active'
                    ))
                    
                    event_id = cursor.lastrowid
                    conn.commit()
                    
                    print(f"📝 Emergency event logged: {vehicle_type} on {road_name or road_id}")
                    return event_id
                    
            except Exception as e:
                print(f"❌ Error logging emergency event: {e}")
                return None

    def update_emergency_event(self, event_id: int, response_time: float = None,
                             override_duration: float = None, status: str = None):
        """
        Update emergency event with additional information
        
        Args:
            event_id: Emergency event ID
            response_time: Time taken to respond to emergency
            override_duration: Duration of emergency override
            status: Event status (active, cleared, resolved)
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    updates = []
                    params = []
                    
                    if response_time is not None:
                        updates.append("response_time = ?")
                        params.append(response_time)
                    
                    if override_duration is not None:
                        updates.append("override_duration = ?")
                        params.append(override_duration)
                    
                    if status is not None:
                        updates.append("status = ?")
                        params.append(status)
                        
                        if status == 'cleared':
                            updates.append("cleared_timestamp = ?")
                            params.append(datetime.now().isoformat())
                    
                    if updates:
                        params.append(event_id)
                        query = f"UPDATE emergency_events SET {', '.join(updates)} WHERE id = ?"
                        cursor.execute(query, params)
                        conn.commit()
                        
            except Exception as e:
                print(f"❌ Error updating emergency event: {e}")

    def log_light_change(self, road_id: str, previous_state: str, new_state: str,
                        road_name: str = None, change_reason: str = 'normal_cycle',
                        emergency_override: bool = False):
        """
        Log traffic light state changes
        
        Args:
            road_id: Road identifier
            previous_state: Previous light state
            new_state: New light state
            road_name: Display name of the road
            change_reason: Reason for the change
            emergency_override: Whether change was due to emergency
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        INSERT INTO light_changes
                        (timestamp, road_id, road_name, previous_state, new_state,
                         change_reason, emergency_override)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        datetime.now().isoformat(),
                        road_id,
                        road_name,
                        previous_state,
                        new_state,
                        change_reason,
                        emergency_override
                    ))
                    
                    conn.commit()
                    
            except Exception as e:
                print(f"❌ Error logging light change: {e}")

    def log_optimization_decision(self, road_id: str, vehicle_count: int, 
                                allocated_green_time: int, priority_score: float,
                                optimization_reason: str, efficiency_score: float = 0.0):
        """
        Log traffic optimization decisions
        
        Args:
            road_id: Road that got green light
            vehicle_count: Number of vehicles on road
            allocated_green_time: Allocated green light duration
            priority_score: Priority score used for decision
            optimization_reason: Reason for selecting this road
            efficiency_score: Calculated efficiency score
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        INSERT INTO optimization_history
                        (timestamp, road_id, vehicle_count, allocated_green_time,
                         priority_score, optimization_reason, efficiency_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        datetime.now().isoformat(),
                        road_id,
                        vehicle_count,
                        allocated_green_time,
                        priority_score,
                        optimization_reason,
                        efficiency_score
                    ))
                    
                    conn.commit()
                    
            except Exception as e:
                print(f"❌ Error logging optimization decision: {e}")

    def get_traffic_statistics(self, hours: int = 24) -> Dict:
        """
        Get traffic statistics for the specified time period
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            dict: Traffic statistics
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Calculate time threshold
                    time_threshold = (datetime.now() - timedelta(hours=hours)).isoformat()
                    
                    # Total vehicles detected
                    cursor.execute("""
                        SELECT SUM(vehicle_count) as total_vehicles
                        FROM traffic_data 
                        WHERE timestamp > ?
                    """, (time_threshold,))
                    
                    total_vehicles = cursor.fetchone()[0] or 0
                    
                    # Emergency events
                    cursor.execute("""
                        SELECT COUNT(*) as emergency_count,
                               AVG(response_time) as avg_response_time
                        FROM emergency_events
                        WHERE timestamp > ?
                    """, (time_threshold,))
                    
                    emergency_data = cursor.fetchone()
                    emergency_count = emergency_data[0] or 0
                    avg_response_time = emergency_data[1] or 0.0
                    
                    # Traffic by road
                    cursor.execute("""
                        SELECT road_id, road_name, 
                               SUM(vehicle_count) as total_vehicles,
                               COUNT(*) as data_points,
                               AVG(traffic_density) as avg_density
                        FROM traffic_data
                        WHERE timestamp > ?
                        GROUP BY road_id, road_name
                    """, (time_threshold,))
                    
                    roads_data = {}
                    for row in cursor.fetchall():
                        road_id, road_name, vehicles, points, avg_density = row
                        roads_data[road_id] = {
                            'name': road_name,
                            'total_vehicles': vehicles or 0,
                            'data_points': points or 0,
                            'avg_density': avg_density or 0.0
                        }
                    
                    # Light cycle efficiency
                    cursor.execute("""
                        SELECT AVG(efficiency_score) as avg_efficiency
                        FROM optimization_history
                        WHERE timestamp > ?
                    """, (time_threshold,))
                    
                    avg_efficiency = cursor.fetchone()[0] or 0.0
                    
                    return {
                        'time_period_hours': hours,
                        'total_vehicles': total_vehicles,
                        'emergency_count': emergency_count,
                        'avg_response_time': avg_response_time,
                        'avg_efficiency': avg_efficiency,
                        'roads_data': roads_data,
                        'emergency_rate': (emergency_count / max(total_vehicles, 1)) * 100
                    }
                    
            except Exception as e:
                print(f"❌ Error getting traffic statistics: {e}")
                return {}

    def get_system_statistics(self) -> Dict:
        """Get current system statistics for dashboard display"""
        stats = self.get_traffic_statistics(hours=24)
        
        return {
            'total_vehicles': stats.get('total_vehicles', 0),
            'emergency_count': stats.get('emergency_count', 0),
            'avg_response_time': stats.get('avg_response_time', 0.0),
            'system_efficiency': stats.get('avg_efficiency', 0.0)
        }

    def get_emergency_history(self, days: int = 7) -> List[Dict]:
        """
        Get emergency event history
        
        Args:
            days: Number of days to look back
            
        Returns:
            list: Emergency events
        """
        with self.connection_lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    time_threshold = (datetime.now() - timedelta(days=days)).isoformat()
                    
                    cursor.execute("""
                        SELECT timestamp, road_id, road_name, vehicle_type,
                               confidence, response_time, override_duration,
                               detection_method, status, cleared_timestamp
                        FROM emergency_events
                        WHERE timestamp > ?
                        ORDER BY timestamp DESC
                    """, (time_threshold,))
                    
                    events = []
                    for row in cursor.fetchall():
                        events.append({
                            'timestamp': row[0],
                            'road_id': row[1],
                            'road_name': row[2],
                            'vehicle_type': row[3],
                            'confidence': row[4],
                            'response_time': row[5],
                            'override_duration': row[6],
                            'detection_method': row[7],
                            'status': row[8],
                            'cleared_timestamp': row[9]
                        })
                    
                    return events
                    
            except Exception as e:
                print(f"❌ Error getting emergency history: {e}")