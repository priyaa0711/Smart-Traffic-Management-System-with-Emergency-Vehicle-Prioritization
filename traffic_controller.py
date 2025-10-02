# ================================================================================
# UPDATED TRAFFIC_CONTROLLER.PY - DYNAMIC TRAFFIC OPTIMIZATION
# ================================================================================

import time
import threading
from datetime import datetime, timedelta
from collections import defaultdict

class TrafficController:
    """
    Advanced Traffic Controller with Dynamic Optimization
    Automatically adjusts light timing based on real-time vehicle counts
    """
    
    def __init__(self, database):
        self.database = database
        
        # Road state management
        self.roads = {}
        self.current_green_road = None
        self.light_cycle_active = False
        
        # Emergency override system
        self.emergency_override_active = False
        self.emergency_road = None
        self.emergency_start_time = None
        self.emergency_duration = 30  # seconds
        self.emergency_types = []
        self.current_green_road = None
        
        # Dynamic optimization settings
        self.optimization_config = {
            'base_green_time': 15,          # Base green light duration
            'min_green_time': 5,            # Minimum green duration
            'max_green_time': 45,           # Maximum green duration  
            'yellow_time': 3,               # Yellow light duration
            'all_red_time': 2,              # All red safety period
            'vehicle_weight_factor': 2,      # How much vehicle count affects timing
            'density_weight_factor': 1.5,   # How much density affects timing
            'emergency_clear_time': 5,      # Buffer time after emergency
            'cycle_update_interval': 3,     # How often to recalculate timing
        }
        
        # Traffic flow statistics
        self.traffic_stats = {
            'total_cycles': 0,
            'emergency_overrides': 0,
            'average_cycle_time': 0,
            'optimization_history': []
        }
        
        # Control thread management
        self.controller_thread = None
        self.controller_active = False
        
        print("🚦 Dynamic Traffic Controller initialized")

    def register_road(self, road_id, name, capacity):
        """Register a new road in the traffic system"""
        self.roads[road_id] = {
            'name': name,
            'capacity': capacity,
            'current_light': 'red',
            'vehicle_count': 0,
            'emergency_active': False,
            'last_green_time': 0,
            'allocated_green_time': self.optimization_config['base_green_time'],
            'priority_score': 0,
            'waiting_time': 0,
            'traffic_density': 0.0
        }
        
        print(f"🛣️  Registered road: {name} (ID: {road_id})")

    def update_road_traffic(self, road_id, vehicle_count, has_emergency, detection_details=None):
        """
        Update traffic information for a specific road
        
        Args:
            road_id: Road identifier
            vehicle_count: Current number of vehicles
            has_emergency: Boolean indicating emergency presence
            detection_details: Detailed detection information
        """
        if road_id not in self.roads:
            print(f"⚠️  Unknown road ID: {road_id}")
            return
        
        road = self.roads[road_id]
        
        # Update vehicle count
        road['vehicle_count'] = vehicle_count
        road['traffic_density'] = vehicle_count / road['capacity'] if road['capacity'] > 0 else 0
        
        # Handle emergency status
        if has_emergency and not road['emergency_active']:
            # New emergency detected
            road['emergency_active'] = True
            emergency_types = []
            
            if detection_details:
                emergency_types = [d.get('class_name', 'emergency') for d in detection_details]
            
            self.handle_emergency_detection(road_id, emergency_types)
            
        elif not has_emergency and road['emergency_active']:
            # Emergency cleared
            road['emergency_active'] = False
            self.handle_emergency_cleared(road_id)
        
        # Update priority score for optimization
        road['priority_score'] = self.calculate_priority_score(road_id)
        
        # Log traffic data
        self.database.log_traffic_data(
            road_id=road_id,
            vehicle_count=vehicle_count,
            has_emergency=has_emergency,
            light_state=road['current_light']
        )

























    def set_default_timing(self):
        """Set default timing for all roads when no traffic detected"""
        print("🔄 Setting default timing - no traffic detected")
        
        for road_id, road_data in self.roads.items():
            road_data['allocated_green_time'] = self.optimization_config['base_green_time']
        
        # Continue with normal cycle using base timing
        if self.roads:
            # Select first available road for default cycle
            default_road = list(self.roads.keys())[0]
            self.change_to_green(default_road, self.optimization_config['base_green_time'])

    def update_timing_optimization(self, green_times):
        """
        Update timing optimization for all roads
        
        Args:
            green_times: Dictionary of {road_id: green_time}
        """
        print("🎯 Updating traffic timing optimization...")
        
        for road_id, green_time in green_times.items():
            if road_id in self.roads:
                self.roads[road_id]['allocated_green_time'] = green_time
                print(f"   {self.roads[road_id]['name']}: {green_time}s green time")

    def optimize_light_sequence(self, priority_road_id, green_times):
        """
        Optimize traffic light sequence based on priority
        
        Args:
            priority_road_id: Road with highest priority
            green_times: Dictionary of green times for each road
        """
        if priority_road_id not in self.roads:
            print(f"⚠️  Priority road {priority_road_id} not found")
            return
        
        priority_green_time = green_times.get(priority_road_id, self.optimization_config['base_green_time'])
        
        print(f"🎯 Traffic sequence optimized:")
        print(f"   Priority: {self.roads[priority_road_id]['name']} ({priority_green_time}s)")
        
        # Execute the optimized sequence
        self.change_to_green(priority_road_id, priority_green_time)

    def check_emergency_override(self):
        """Check if emergency override should be deactivated"""
        if not self.emergency_override_active or not self.emergency_start_time:
            return
        
        elapsed_time = time.time() - self.emergency_start_time
        
        if elapsed_time > self.emergency_duration:
            # Check if emergency is still active on the road
            if self.emergency_road in self.roads:
                road_data = self.roads[self.emergency_road]
                if not road_data.get('emergency_active', False):
                    self.deactivate_emergency_override()
                else:
                    # Extend override if emergency still active
                    print(f"🚨 Extending emergency override - still active")
                    self.emergency_start_time = time.time()

    def update_road_traffic(self, road_id, vehicle_count, has_emergency, detection_details=None):
        """
        Update traffic information for a specific road
        
        Args:
            road_id: Road identifier
            vehicle_count: Current number of vehicles
            has_emergency: Boolean indicating emergency presence
            detection_details: Detailed detection information
        """
        if road_id not in self.roads:
            print(f"⚠️  Road {road_id} not registered in controller")
            return
        
        road = self.roads[road_id]
        
        # Update vehicle count
        road['vehicle_count'] = vehicle_count
        road['traffic_density'] = vehicle_count / road['capacity'] if road['capacity'] > 0 else 0
        
        # Handle emergency status
        if has_emergency and not road.get('emergency_active', False):
            # New emergency detected
            road['emergency_active'] = True
            emergency_types = []
            
            if detection_details:
                emergency_types = [d.get('class_name', 'emergency') for d in detection_details]
            
            print(f"🚨 Controller: Emergency detected on {road['name']}")
            
            # Don't auto-activate override here, let the main system handle it
            
        elif not has_emergency and road.get('emergency_active', False):
            # Emergency cleared
            road['emergency_active'] = False
            print(f"✅ Controller: Emergency cleared on {road['name']}")
        
        # Update priority score for optimization
        road['priority_score'] = self.calculate_priority_score(road_id)




















































    def calculate_priority_score(self, road_id):
        """
        Calculate dynamic priority score for traffic optimization
        
        Args:
            road_id: Road identifier
            
        Returns:
            float: Priority score (higher = more priority)
        """
        road = self.roads[road_id]
        
        # Emergency vehicles get absolute priority
        if road['emergency_active']:
            return 10000 + road['vehicle_count']
        
        # Base score from vehicle count
        vehicle_score = road['vehicle_count'] * self.optimization_config['vehicle_weight_factor']
        
        # Density factor (heavily loaded roads get priority)
        density_score = road['traffic_density'] * self.optimization_config['density_weight_factor'] * 100
        
        # Waiting time factor (roads that haven't had green light recently)
        current_time = time.time()
        waiting_time = current_time - road['last_green_time']
        waiting_score = min(waiting_time / 60, 5) * 10  # Max 5 minutes, 10 points per minute
        
        # Capacity utilization bonus
        if road['traffic_density'] > 0.7:  # Over 70% capacity
            capacity_bonus = 50
        elif road['traffic_density'] > 0.5:  # Over 50% capacity  
            capacity_bonus = 20
        else:
            capacity_bonus = 0
        
        total_score = vehicle_score + density_score + waiting_score + capacity_bonus
        
        return total_score

    def calculate_optimal_green_time(self, road_id):
        """
        Calculate optimal green light duration for a road
        
        Args:
            road_id: Road identifier
            
        Returns:
            int: Optimal green time in seconds
        """
        road = self.roads[road_id]
        
        # Emergency override gets extended time
        if road['emergency_active']:
            return self.emergency_duration
        
        base_time = self.optimization_config['base_green_time']
        
        # Factor 1: Vehicle count influence
        vehicle_count = road['vehicle_count']
        vehicle_factor = min(vehicle_count / 15, 2.0)  # Max 2x multiplier for 15+ vehicles
        
        # Factor 2: Traffic density influence  
        density_factor = road['traffic_density']
        
        # Factor 3: Queue clearing time estimation
        # Assume 2 seconds per vehicle to clear intersection
        estimated_clear_time = vehicle_count * 2
        
        # Calculate dynamic green time
        dynamic_time = max(
            base_time,  # Minimum base time
            estimated_clear_time,  # Time needed to clear current queue
            base_time * (1 + vehicle_factor * 0.3 + density_factor * 0.5)  # Adaptive scaling
        )
        
        # Apply constraints
        optimal_time = max(
            self.optimization_config['min_green_time'],
            min(dynamic_time, self.optimization_config['max_green_time'])
        )
        
        return int(optimal_time)

    def get_next_priority_road(self):
        """
        Determine which road should get the next green light
        
        Returns:
            str: Road ID with highest priority, or None if no roads
        """
        if not self.roads:
            return None
        
        # Check for emergency override first
        emergency_roads = [road_id for road_id, road in self.roads.items() 
                          if road['emergency_active']]
        
        if emergency_roads:
            # Return highest priority emergency road
            return max(emergency_roads, 
                      key=lambda rid: self.roads[rid]['priority_score'])
        
        # Normal traffic optimization
        # Filter out roads with no vehicles (unless all roads are empty)
        roads_with_traffic = {rid: road for rid, road in self.roads.items() 
                             if road['vehicle_count'] > 0}
        
        if not roads_with_traffic:
            # No traffic anywhere, use round-robin or default
            return self.get_round_robin_next()
        
        # Return road with highest priority score
        return max(roads_with_traffic.items(), 
                  key=lambda item: item[1]['priority_score'])[0]

    def get_round_robin_next(self):
        """Get next road in round-robin fashion"""
        if not self.roads:
            return None
        
        road_ids = list(self.roads.keys())
        
        if self.current_green_road is None:
            return road_ids[0]
        
        try:
            current_index = road_ids.index(self.current_green_road)
            next_index = (current_index + 1) % len(road_ids)
            return road_ids[next_index]
        except ValueError:
            return road_ids[0]

    def start_traffic_control(self):
        """Start the main traffic control loop"""
        if self.controller_active:
            print("⚠️  Traffic controller already running")
            return
        
        self.controller_active = True
        self.controller_thread = threading.Thread(
            target=self.traffic_control_loop,
            daemon=True
        )
        self.controller_thread.start()
        
        print("🚀 Traffic control system started")

    def stop_traffic_control(self):
        """Stop the traffic control system"""
        self.controller_active = False
        
        if self.controller_thread and self.controller_thread.is_alive():
            self.controller_thread.join(timeout=5)
        
        print("🛑 Traffic control system stopped")

    def traffic_control_loop(self):
        """Main traffic control loop with dynamic optimization"""
        print("🔄 Starting dynamic traffic control loop")
        
        while self.controller_active:
            try:
                if self.emergency_override_active:
                    # Handle emergency override
                    self.handle_emergency_override()
                else:
                    # Normal traffic optimization
                    self.execute_optimized_traffic_cycle()
                
                # Brief pause before next cycle evaluation
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Traffic control error: {e}")
                time.sleep(5)  # Longer wait on error

    def execute_optimized_traffic_cycle(self):
        """Execute one optimized traffic light cycle"""
        
        # Determine next road to get green light
        next_green_road = self.get_next_priority_road()
        
        if not next_green_road:
            print("⚠️  No roads available for traffic control")
            time.sleep(5)
            return
        
        # Skip if same road is already green and still has optimal time
        if (self.current_green_road == next_green_road and 
            self.roads[next_green_road]['current_light'] == 'green'):
            time.sleep(self.optimization_config['cycle_update_interval'])
            return
        
        # Calculate optimal green time for selected road
        optimal_green_time = self.calculate_optimal_green_time(next_green_road)
        
        # Execute light change sequence
        self.change_to_green(next_green_road, optimal_green_time)
        
        # Update statistics
        self.traffic_stats['total_cycles'] += 1
        
        # Log optimization decision
        road_name = self.roads[next_green_road]['name']
        vehicle_count = self.roads[next_green_road]['vehicle_count']
        priority_score = self.roads[next_green_road]['priority_score']
        
        print(f"🎯 Optimized cycle: {road_name} → GREEN for {optimal_green_time}s")
        print(f"   Vehicles: {vehicle_count}, Priority: {priority_score:.1f}")
        
        # Store optimization history
        self.traffic_stats['optimization_history'].append({
            'timestamp': datetime.now(),
            'road_id': next_green_road,
            'road_name': road_name,
            'vehicle_count': vehicle_count,
            'green_time': optimal_green_time,
            'priority_score': priority_score
        })
        
        # Keep only recent history
        if len(self.traffic_stats['optimization_history']) > 100:
            self.traffic_stats['optimization_history'].pop(0)

    def change_to_green(self, road_id, green_duration):
        """
        Change traffic lights to give green to specified road
        
        Args:
            road_id: Road to turn green
            green_duration: Duration for green light
        """
        if road_id not in self.roads:
            print(f"❌ Invalid road ID: {road_id}")
            return
        
        # Phase 1: Set all lights to red (safety period)
        if self.current_green_road != road_id:
            self.set_all_lights_red()
            time.sleep(self.optimization_config['all_red_time'])
        
        # Phase 2: Set selected road to green
        self.set_road_light(road_id, 'green')
        self.current_green_road = road_id
        self.roads[road_id]['last_green_time'] = time.time()
        self.roads[road_id]['allocated_green_time'] = green_duration
        
        # Phase 3: Wait for green duration
        time.sleep(green_duration)
        
        # Phase 4: Yellow transition
        self.set_road_light(road_id, 'yellow')
        time.sleep(self.optimization_config['yellow_time'])
        
        # Phase 5: Red
        self.set_road_light(road_id, 'red')

    def set_all_lights_red(self):
        """Set all traffic lights to red"""
        for road_id in self.roads:
            self.set_road_light(road_id, 'red')

    def set_road_light(self, road_id, state):
        """
        Set individual road traffic light state
        
        Args:
            road_id: Road identifier  
            state: 'red', 'yellow', or 'green'
        """
        if road_id not in self.roads:
            return
        
        old_state = self.roads[road_id]['current_light']
        self.roads[road_id]['current_light'] = state
        
        if old_state != state:
            road_name = self.roads[road_id]['name']
            print(f"🚦 {road_name}: {old_state.upper()} → {state.upper()}")
            
            # Log state change
            self.database.log_light_change(road_id, old_state, state)

    def handle_emergency_detection(self, road_id, emergency_types):
        """
        Handle emergency vehicle detection
        
        Args:
            road_id: Road where emergency was detected
            emergency_types: List of emergency vehicle types
        """
        if self.emergency_override_active:
            return  # Already in emergency mode
        
        self.activate_emergency_override(road_id, emergency_types)

    def activate_emergency_override(self, road_id, emergency_types):
        """
        Activate emergency override mode
        
        Args:
            road_id: Road with emergency vehicle
            emergency_types: Types of emergency vehicles detected
        """
        print(f"🚨 EMERGENCY OVERRIDE ACTIVATED")
        print(f"   Road: {self.roads[road_id]['name']}")
        print(f"   Vehicle types: {', '.join(emergency_types)}")
        
        self.emergency_override_active = True
        self.emergency_road = road_id
        self.emergency_start_time = time.time()
        self.emergency_types = emergency_types
        
        # Immediately clear path for emergency vehicle
        self.execute_emergency_override()
        
        # Update statistics
        self.traffic_stats['emergency_overrides'] += 1
        
        # Log emergency event
        self.database.log_emergency_event(
            road_id=road_id,
            vehicle_type=', '.join(emergency_types),
            confidence=1.0,  # High confidence for emergency override
            timestamp=datetime.now()
        )

    def execute_emergency_override(self):
        """Execute emergency traffic override"""
        if not self.emergency_override_active or not self.emergency_road:
            return
        
        emergency_road_name = self.roads[self.emergency_road]['name']
        print(f"🚦 Clearing path for emergency vehicle on {emergency_road_name}")
        
        # Phase 1: All lights red for safety
        self.set_all_lights_red()
        time.sleep(1)  # Brief safety pause
        
        # Phase 2: Green light for emergency road
        self.set_road_light(self.emergency_road, 'green')
        self.current_green_road = self.emergency_road
        
        print(f"✅ Emergency path cleared - {emergency_road_name} is GREEN")

    def handle_emergency_override(self):
        """Handle ongoing emergency override"""
        if not self.emergency_override_active:
            return
        
        current_time = time.time()
        elapsed_time = current_time - self.emergency_start_time
        
        # Check if emergency override should end
        if elapsed_time > self.emergency_duration:
            # Check if emergency is still active
            emergency_road = self.roads[self.emergency_road]
            
            if not emergency_road['emergency_active']:
                # Emergency cleared, deactivate override
                self.deactivate_emergency_override()
            else:
                # Emergency still active, extend override
                print(f"🚨 Extending emergency override - still active on {emergency_road['name']}")
                self.emergency_start_time = current_time  # Reset timer
        
        # Keep emergency road green during override
        if self.roads[self.emergency_road]['current_light'] != 'green':
            self.set_road_light(self.emergency_road, 'green')

    def deactivate_emergency_override(self):
        """Deactivate emergency override and return to normal operation"""
        if not self.emergency_override_active:
            return
        
        emergency_duration = time.time() - self.emergency_start_time
        emergency_road_name = self.roads[self.emergency_road]['name']
        
        print(f"✅ Emergency override deactivated")
        print(f"   Duration: {emergency_duration:.1f} seconds")
        print(f"   Road: {emergency_road_name}")
        
        # Clear emergency state
        self.emergency_override_active = False
        self.emergency_road = None
        self.emergency_start_time = None
        self.emergency_types = []
        
        # Brief transition period before resuming normal operation
        self.set_all_lights_red()
        time.sleep(self.optimization_config['emergency_clear_time'])
        
        print("🔄 Resuming normal traffic optimization")

    def handle_emergency_cleared(self, road_id):
        """Handle when emergency vehicle clears from a road"""
        if self.emergency_override_active and self.emergency_road == road_id:
            # Emergency cleared from override road
            print(f"✅ Emergency vehicle cleared from {self.roads[road_id]['name']}")
            # Override will be deactivated in the next cycle check

    def get_system_status(self):
        """
        Get comprehensive system status
        
        Returns:
            dict: System status information
        """
        status = {
            'controller_active': self.controller_active,
            'emergency_override_active': self.emergency_override_active,
            'current_green_road': self.current_green_road,
            'total_roads': len(self.roads),
            'roads_status': {},
            'statistics': self.traffic_stats.copy(),
            'configuration': self.optimization_config.copy()
        }
        
        # Add individual road status
        for road_id, road in self.roads.items():
            status['roads_status'][road_id] = {
                'name': road['name'],
                'vehicle_count': road['vehicle_count'],
                'traffic_density': road['traffic_density'],
                'current_light': road['current_light'],
                'emergency_active': road['emergency_active'],
                'priority_score': road['priority_score'],
                'allocated_green_time': road['allocated_green_time']
            }
        
        # Add emergency information if active
        if self.emergency_override_active:
            status['emergency_info'] = {
                'emergency_road': self.emergency_road,
                'emergency_road_name': self.roads[self.emergency_road]['name'],
                'emergency_types': self.emergency_types,
                'duration': time.time() - self.emergency_start_time if self.emergency_start_time else 0,
                'remaining_time': max(0, self.emergency_duration - (time.time() - self.emergency_start_time))
            }
        
        return status

    def update_optimization_config(self, new_config):
        """
        Update traffic optimization configuration
        
        Args:
            new_config: Dictionary with new configuration values
        """
        for key, value in new_config.items():
            if key in self.optimization_config:
                old_value = self.optimization_config[key]
                self.optimization_config[key] = value
                print(f"🔧 Updated {key}: {old_value} → {value}")
            else:
                print(f"⚠️  Unknown configuration key: {key}")

    def get_optimization_recommendations(self):
        """
        Get recommendations for traffic optimization based on historical data
        
        Returns:
            dict: Optimization recommendations
        """
        if len(self.traffic_stats['optimization_history']) < 10:
            return {"message": "Insufficient data for recommendations"}
        
        history = self.traffic_stats['optimization_history']
        recent_history = history[-50:]  # Last 50 cycles
        
        recommendations = {}
        
        # Analyze road usage patterns
        road_usage = defaultdict(list)
        for record in recent_history:
            road_usage[record['road_id']].append({
                'vehicle_count': record['vehicle_count'],
                'green_time': record['green_time']
            })
        
        for road_id, usage_data in road_usage.items():
            if not usage_data:
                continue
                
            avg_vehicles = sum(d['vehicle_count'] for d in usage_data) / len(usage_data)
            avg_green_time = sum(d['green_time'] for d in usage_data) / len(usage_data)
            
            road_name = self.roads[road_id]['name']
            
            # Generate recommendations
            if avg_vehicles > 10 and avg_green_time < 20:
                recommendations[road_id] = {
                    'road_name': road_name,
                    'recommendation': 'Increase base green time',
                    'reason': f'High average traffic ({avg_vehicles:.1f} vehicles) with short green time ({avg_green_time:.1f}s)',
                    'suggested_action': 'Consider increasing base_green_time or max_green_time'
                }
            elif avg_vehicles < 3 and avg_green_time > 20:
                recommendations[road_id] = {
                    'road_name': road_name,
                    'recommendation': 'Decrease base green time',
                    'reason': f'Low average traffic ({avg_vehicles:.1f} vehicles) with long green time ({avg_green_time:.1f}s)',
                    'suggested_action': 'Consider decreasing base_green_time'
                }
        
        return recommendations

    def export_traffic_data(self, filename=None):
        """
        Export traffic data for analysis
        
        Args:
            filename: Output filename (optional)
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"traffic_data_export_{timestamp}.json"
        
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'system_status': self.get_system_status(),
            'optimization_history': self.traffic_stats['optimization_history'],
            'recommendations': self.get_optimization_recommendations()
        }
        
        try:
            import json
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            print(f"📊 Traffic data exported to {filename}")
            return filename
        except Exception as e:
            print(f"❌ Export error: {e}")
            return None

# ================================================================================
# TRAFFIC OPTIMIZATION ALGORITHMS
# ================================================================================

class TrafficOptimizer:
    """
    Advanced traffic optimization algorithms
    """
    
    def __init__(self, controller):
        self.controller = controller
        
    def adaptive_timing_algorithm(self, traffic_data):
        """
        Adaptive timing algorithm based on current traffic conditions
        
        Args:
            traffic_data: Current traffic data for all roads
            
        Returns:
            dict: Optimized timing for each road
        """
        optimized_timing = {}
        total_vehicles = sum(data['vehicle_count'] for data in traffic_data.values())
        
        if total_vehicles == 0:
            # No traffic, use minimal timing
            for road_id in traffic_data:
                optimized_timing[road_id] = {
                    'green_time': 10,
                    'priority': 0
                }
            return optimized_timing
        
        for road_id, data in traffic_data.items():
            vehicle_count = data['vehicle_count']
            capacity = data.get('capacity', 50)
            
            # Calculate traffic intensity
            intensity = vehicle_count / total_vehicles if total_vehicles > 0 else 0
            density = vehicle_count / capacity if capacity > 0 else 0
            
            # Base time allocation
            base_time = 15
            
            # Adjust based on traffic intensity
            intensity_factor = intensity * 30  # Up to 30 seconds based on relative traffic
            
            # Adjust based on density
            density_factor = density * 20  # Up to 20 seconds based on road utilization
            
            # Calculate final green time
            green_time = base_time + intensity_factor + density_factor
            
            # Apply constraints
            green_time = max(5, min(green_time, 45))
            
            optimized_timing[road_id] = {
                'green_time': int(green_time),
                'priority': vehicle_count,
                'intensity': intensity,
                'density': density
            }
        
        return optimized_timing

    def predict_traffic_flow(self, historical_data, prediction_minutes=10):
        """
        Predict traffic flow for the next few minutes
        
        Args:
            historical_data: Historical traffic data
            prediction_minutes: Minutes to predict ahead
            
        Returns:
            dict: Predicted traffic for each road
        """
        # Simplified prediction based on recent trends
        predictions = {}
        
        for road_id, history in historical_data.items():
            if len(history) < 5:
                # Insufficient data, use current state
                current_vehicles = history[-1]['vehicle_count'] if history else 0
                predictions[road_id] = current_vehicles
                continue
            
            # Simple trend analysis
            recent_counts = [h['vehicle_count'] for h in history[-10:]]
            
            if len(recent_counts) >= 3:
                # Calculate trend
                trend = (recent_counts[-1] - recent_counts[0]) / len(recent_counts)
                predicted_count = recent_counts[-1] + (trend * prediction_minutes)
                predictions[road_id] = max(0, int(predicted_count))
            else:
                predictions[road_id] = recent_counts[-1]
        
        return predictions

# ================================================================================
# TESTING AND SIMULATION
# ================================================================================

def simulate_traffic_scenario(controller, scenario_duration=300):
    """
    Simulate a traffic scenario for testing
    
    Args:
        controller: TrafficController instance
        scenario_duration: Simulation duration in seconds
    """
    print(f"🎭 Starting traffic simulation for {scenario_duration} seconds")
    
    # Register test roads
    test_roads = [
        {"id": "north", "name": "North Road", "capacity": 50},
        {"id": "south", "name": "South Road", "capacity": 60}, 
        {"id": "east", "name": "East Road", "capacity": 40},
        {"id": "west", "name": "West Road", "capacity": 45}
    ]
    
    for road in test_roads:
        controller.register_road(road["id"], road["name"], road["capacity"])
    
    # Start traffic control
    controller.start_traffic_control()
    
    # Simulate varying traffic conditions
    import random
    simulation_start = time.time()
    
    while time.time() - simulation_start < scenario_duration:
        for road in test_roads:
            road_id = road["id"]
            
            # Simulate random traffic
            vehicle_count = random.randint(0, 15)
            
            # Occasionally simulate emergency
            has_emergency = random.random() < 0.05  # 5% chance
            emergency_details = []
            
            if has_emergency:
                emergency_details = [{
                    'class_name': random.choice(['ambulance', 'fire_truck', 'police_car']),
                    'confidence': 0.95
                }]
            
            controller.update_road_traffic(road_id, vehicle_count, has_emergency, emergency_details)
        
        time.sleep(2)  # Update every 2 seconds
    
    # Stop simulation
    controller.stop_traffic_control()
    
    # Print results
    status = controller.get_system_status()
    print("\n📊 SIMULATION RESULTS:")
    print(f"   Total cycles: {status['statistics']['total_cycles']}")
    print(f"   Emergency overrides: {status['statistics']['emergency_overrides']}")
    
    return status

if __name__ == "__main__":
    # Test the traffic controller
    from database import Database
    
    db = Database()
    controller = TrafficController(db)
    
    print("🧪 Testing Traffic Controller...")
    simulate_traffic_scenario(controller, scenario_duration=60)
    
    print("✅ Traffic Controller test completed")