# ================================================================================
# COMPLETE MAIN.PY - INTELLIGENT TRAFFIC MANAGEMENT SYSTEM
# ================================================================================

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime
import os
import json

# Import project modules
from road import Road
from traffic_controller import TrafficController
from database import Database
from detection import ColabTrainedEmergencyDetector

class TrafficManagementSystem:
    """
    Complete Traffic Management System with Dynamic Optimization
    """
    
    def __init__(self):
        """Initialize the traffic management system"""
        print("🚦 Initializing Traffic Management System...")
        
        # Initialize core components
        self.database = Database()
        self.detector = ColabTrainedEmergencyDetector("best.pt")
        self.controller = TrafficController(self.database)
        
        # Road configuration with automatic vehicle counting
        self.roads_config = [
            {"name": "North Road", "capacity": 50, "file_path": "samples/video2.mp4"},
            {"name": "South Road", "capacity": 60, "file_path": "samples/video3.mp4"},
            {"name": "East Road", "capacity": 40, "file_path": "samples/video5.mp4"},
            {"name": "West Road", "capacity": 45, "file_path": "samples/traffic_video.mp4"},
        ]
        
        # Initialize roads
        self.roads = {}
        
        # System state
        self.system_running = False
        self.monitoring_threads = {}
        self.start_time = time.time()
        
        # Traffic optimization settings
        self.optimization_config = {
            'base_green_time': 15,
            'max_green_time': 45,
            'min_green_time': 5,
            'vehicle_weight': 2,
            'emergency_override_time': 30,
            'optimization_interval': 5,
        }
        
        # Initialize roads after controller is ready
        self.initialize_roads()
        
        # GUI components
        self.root = None
        self.road_status_widgets = {}
        self.stats_labels = {}
        self.emergency_log = None
        self.start_button = None
        self.stop_button = None
        self.status_label = None
        
        print("✅ Traffic Management System initialized successfully")

    def initialize_roads(self):
        """Initialize roads with proper registration in traffic controller"""
        print("\n📹 Initializing road monitoring systems...")
        
        for i, config in enumerate(self.roads_config):
            road_id = f"road_{i+1}"
            
            # Verify video file exists
            if not os.path.exists(config['file_path']):
                print(f"⚠️  Warning: Video file not found - {config['file_path']}")
                continue
            
            # CRITICAL: Register road in controller FIRST
            self.controller.register_road(
                road_id=road_id,
                name=config['name'], 
                capacity=config['capacity']
            )
            
            # Then create road object
            road = Road(
                road_id=road_id,
                name=config['name'],
                capacity=config['capacity'],
                video_path=config['file_path'],
                detector=self.detector,
                controller=self.controller
            )
            
            self.roads[road_id] = road
            print(f"✅ {config['name']} initialized and registered")
        
        print(f"📊 Total roads initialized: {len(self.roads)}")
        
        # Debug: Print registered roads
        print("🔍 Roads registered in controller:")
        for road_id, road_data in self.controller.roads.items():
            print(f"   {road_id}: {road_data['name']}")

    def setup_gui(self):
        """Setup the main GUI dashboard"""
        self.root = tk.Tk()
        self.root.title("🚦 Intelligent Traffic Management System")
        self.root.geometry("1200x800")
        self.root.configure(bg='#2c3e50')
        
        # Main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(
            main_frame, 
            text="🚦 INTELLIGENT TRAFFIC MANAGEMENT SYSTEM",
            font=('Arial', 18, 'bold'),
            bg='#2c3e50',
            fg='white'
        )
        title_label.pack(pady=10)
        
        # Setup GUI panels
        self.setup_control_panel(main_frame)
        self.setup_road_status_panel(main_frame)
        self.setup_statistics_panel(main_frame)
        self.setup_emergency_panel(main_frame)

    def setup_control_panel(self, parent):
        """Setup system control panel"""
        control_frame = ttk.LabelFrame(parent, text="🎛️ System Controls", padding="10")
        control_frame.pack(fill=tk.X, pady=5)
        
        # System control buttons
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X)
        
        self.start_button = ttk.Button(
            btn_frame,
            text="🚀 Start System",
            command=self.start_system
        )
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(
            btn_frame,
            text="🛑 Stop System",
            command=self.stop_system,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Emergency override button
        self.emergency_button = ttk.Button(
            btn_frame,
            text="🚨 Emergency Override",
            command=self.manual_emergency_override
        )
        self.emergency_button.pack(side=tk.LEFT, padx=5)
        
        # Debug button
        self.debug_button = ttk.Button(
            btn_frame,
            text="🔍 Debug System",
            command=self.debug_system_status
        )
        self.debug_button.pack(side=tk.LEFT, padx=5)
        
        # Test detection button
        self.test_button = ttk.Button(
            btn_frame,
            text="🧪 Test Detection",
            command=self.test_detection
        )
        self.test_button.pack(side=tk.LEFT, padx=5)
        
        # System status
        self.status_label = tk.Label(
            control_frame,
            text="System Status: ⏹️ Stopped",
            font=('Arial', 12, 'bold'),
            bg='#ecf0f1'
        )
        self.status_label.pack(pady=5)

    def setup_road_status_panel(self, parent):
        """Setup road monitoring status panel"""
        roads_frame = ttk.LabelFrame(parent, text="🛣️ Road Status & Traffic Optimization", padding="10")
        roads_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Header
        header_frame = ttk.Frame(roads_frame)
        header_frame.pack(fill=tk.X, pady=5)
        
        headers = ["Road", "🚗 Vehicles", "🚦 Light", "⏱️ Green Time", "🚨 Emergency", "📊 Status"]
        for i, header in enumerate(headers):
            label = tk.Label(header_frame, text=header, font=('Arial', 10, 'bold'), width=15)
            label.grid(row=0, column=i, padx=5, pady=2)
        
        # Road status rows
        for i, (road_id, road) in enumerate(self.roads.items()):
            row_frame = ttk.Frame(roads_frame)
            row_frame.pack(fill=tk.X, pady=2)
            
            widgets = {}
            
            # Road name
            widgets['name'] = tk.Label(row_frame, text=road.name, width=15, font=('Arial', 9))
            widgets['name'].grid(row=0, column=0, padx=5)
            
            # Vehicle count
            widgets['vehicles'] = tk.Label(row_frame, text="0", width=15, font=('Arial', 9, 'bold'), fg='blue')
            widgets['vehicles'].grid(row=0, column=1, padx=5)
            
            # Traffic light status
            widgets['light'] = tk.Label(row_frame, text="🔴 RED", width=15, font=('Arial', 9))
            widgets['light'].grid(row=0, column=2, padx=5)
            
            # Green time allocation
            widgets['green_time'] = tk.Label(row_frame, text="15s", width=15, font=('Arial', 9))
            widgets['green_time'].grid(row=0, column=3, padx=5)
            
            # Emergency status
            widgets['emergency'] = tk.Label(row_frame, text="✅ Clear", width=15, font=('Arial', 9), fg='green')
            widgets['emergency'].grid(row=0, column=4, padx=5)
            
            # Monitoring status
            widgets['status'] = tk.Label(row_frame, text="📹 Ready", width=15, font=('Arial', 9))
            widgets['status'].grid(row=0, column=5, padx=5)
            
            self.road_status_widgets[road_id] = widgets

    def setup_statistics_panel(self, parent):
        """Setup system statistics panel"""
        stats_frame = ttk.LabelFrame(parent, text="📊 System Statistics", padding="10")
        stats_frame.pack(fill=tk.X, pady=5)
        
        stats_content = ttk.Frame(stats_frame)
        stats_content.pack(fill=tk.X)
        
        # Statistics labels
        stats = [
            ("Total Vehicles", "total_vehicles"),
            ("Emergency Vehicles", "emergency_vehicles"),
            ("System Uptime", "uptime"),
            ("Detection Accuracy", "accuracy")
        ]
        
        for i, (label_text, key) in enumerate(stats):
            label = tk.Label(stats_content, text=f"{label_text}: ", font=('Arial', 10))
            label.grid(row=i//2, column=(i%2)*2, sticky='w', padx=10, pady=2)
            
            value_label = tk.Label(stats_content, text="0", font=('Arial', 10, 'bold'), fg='blue')
            value_label.grid(row=i//2, column=(i%2)*2+1, sticky='w', padx=5, pady=2)
            
            self.stats_labels[key] = value_label

    def setup_emergency_panel(self, parent):
        """Setup emergency alerts panel"""
        emergency_frame = ttk.LabelFrame(parent, text="🚨 Emergency Alerts", padding="10")
        emergency_frame.pack(fill=tk.X, pady=5)
        
        # Emergency log with scrollbar
        log_frame = ttk.Frame(emergency_frame)
        log_frame.pack(fill=tk.X)
        
        self.emergency_log = tk.Text(
            log_frame,
            height=6,
            width=100,
            font=('Courier', 9),
            bg='#1a1a1a',
            fg='#00ff00'
        )
        self.emergency_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.emergency_log.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.emergency_log.config(yscrollcommand=scrollbar.set)

    def start_system(self):
        """Start the traffic management system"""
        if self.system_running:
            return
        
        print("🚀 Starting Traffic Management System...")
        
        # Verify roads are registered
        missing_roads = []
        for road_id, road in self.roads.items():
            if road_id not in self.controller.roads:
                print(f"⚠️  Re-registering {road.name}")
                self.controller.register_road(road_id, road.name, road.capacity)
                missing_roads.append(road_id)
        
        if missing_roads:
            print(f"✅ Re-registered {len(missing_roads)} roads")
        
        self.system_running = True
        self.start_time = time.time()
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_label.config(text="System Status: 🟢 Running", fg='green')
        
        # Start controller
        self.controller.start_traffic_control()
        
        # Start monitoring threads
        for road_id, road in self.roads.items():
            thread = threading.Thread(
                target=self.monitor_road,
                args=(road_id, road),
                daemon=True
            )
            thread.start()
            self.monitoring_threads[road_id] = thread
            print(f"📹 Started monitoring: {road.name}")
        
        # Start traffic optimization
        optimization_thread = threading.Thread(
            target=self.traffic_optimization_loop,
            daemon=True
        )
        optimization_thread.start()
        
        # Start GUI updates
        gui_thread = threading.Thread(
            target=self.update_gui_loop,
            daemon=True
        )
        gui_thread.start()
        
        self.log_emergency("🚀 System started - Dynamic optimization active")

    def stop_system(self):
        """Stop the traffic management system"""
        if not self.system_running:
            return
            
        self.system_running = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text="System Status: ⏹️ Stopped", fg='red')
        
        # Stop controller
        self.controller.stop_traffic_control()
        
        print("🛑 Traffic Management System stopped")
        self.log_emergency("🛑 System stopped")

    def monitor_road(self, road_id, road):
        """Monitor individual road with automatic vehicle detection"""
        print(f"🎬 Starting monitoring for {road.name}")
        
        while self.system_running:
            try:
                # Get current traffic condition
                vehicle_count, has_emergency, detection_details = road.get_current_traffic_condition()
                
                # Update road status
                road.current_vehicle_count = vehicle_count
                
                # Update controller
                self.controller.update_road_traffic(
                    road_id, vehicle_count, has_emergency, detection_details
                )
                
                # Log to database
                try:
                    self.database.log_traffic_data(
                        road_id=road_id,
                        road_name=road.name,
                        vehicle_count=vehicle_count,
                        has_emergency=has_emergency,
                        light_state=road.current_light_state,
                        traffic_density=vehicle_count / road.capacity if road.capacity > 0 else 0
                    )
                except Exception as db_error:
                    print(f"⚠️  Database error for {road.name}: {db_error}")
                
                # Handle emergency
                if has_emergency and not road.emergency_active:
                    self.handle_emergency_detection(road_id, road, detection_details)
                
                print(f"📊 {road.name}: {vehicle_count} vehicles, Emergency: {has_emergency}")
                
                time.sleep(2)
                
            except Exception as e:
                print(f"❌ Monitoring error for {road.name}: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(5)

    def handle_emergency_detection(self, road_id, road, detection_details):
        """Handle emergency vehicle detection"""
        try:
            emergency_types = [d.get('class_name', 'emergency') for d in detection_details if d]
            emergency_str = ', '.join(set(emergency_types)) if emergency_types else 'emergency'
            
            print(f"🚨 EMERGENCY DETECTED: {emergency_str} on {road.name}")
            
            # Activate emergency override
            success = self.controller.activate_emergency_override(road_id, emergency_types)
            if success:
                road.emergency_active = True
                road.emergency_start_time = time.time()
                
                self.log_emergency(f"🚨 EMERGENCY: {emergency_str} on {road.name}")
                
                # Store in database
                for detail in detection_details:
                    if detail:
                        self.database.log_emergency_event(
                            road_id=road_id,
                            road_name=road.name,
                            vehicle_type=detail.get('class_name', 'emergency'),
                            confidence=detail.get('confidence', 1.0)
                        )
            else:
                print(f"❌ Failed to activate emergency override for {road.name}")
            
        except Exception as e:
            print(f"❌ Emergency detection error: {e}")
            import traceback
            traceback.print_exc()

    def traffic_optimization_loop(self):
        """Traffic optimization loop"""
        print("🎯 Traffic optimization started")
        
        while self.system_running:
            try:
                if not self.controller.emergency_override_active:
                    self.optimize_traffic_flow()
                else:
                    self.controller.check_emergency_override()
                
                time.sleep(self.optimization_config['optimization_interval'])
                
            except Exception as e:
                print(f"❌ Optimization error: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(5)

    def optimize_traffic_flow(self):
        """Optimize traffic flow based on vehicle counts"""
        try:
            traffic_data = {}
            total_vehicles = 0
            
            for road_id, road in self.roads.items():
                if road_id in self.controller.roads:
                    vehicle_count = road.current_vehicle_count
                    traffic_data[road_id] = {
                        'vehicles': vehicle_count,
                        'capacity': road.capacity,
                        'density': vehicle_count / road.capacity if road.capacity > 0 else 0,
                        'road': road
                    }
                    total_vehicles += vehicle_count
            
            if total_vehicles == 0:
                return
            
            # Calculate dynamic green times
            green_times = self.calculate_dynamic_green_times(traffic_data, total_vehicles)
            
            # Find highest traffic road
            if traffic_data:
                highest_traffic_road = max(traffic_data.items(), key=lambda x: x[1]['vehicles'])
                
                road_id = highest_traffic_road[0]
                vehicle_count = highest_traffic_road[1]['vehicles']
                green_time = green_times.get(road_id, self.optimization_config['base_green_time'])
                
                print(f"🎯 Optimization: {highest_traffic_road[1]['road'].name} gets {green_time}s (vehicles: {vehicle_count})")
                
                # Apply optimization
                self.controller.change_to_green(road_id, green_time)
        
        except Exception as e:
            print(f"❌ Traffic flow optimization error: {e}")
            import traceback
            traceback.print_exc()

    def calculate_dynamic_green_times(self, traffic_data, total_vehicles):
        """Calculate dynamic green times based on traffic density"""
        green_times = {}
        base_time = self.optimization_config['base_green_time']
        
        for road_id, data in traffic_data.items():
            vehicles = data['vehicles']
            capacity = data['capacity']
            
            if total_vehicles > 0:
                # Calculate traffic ratio
                traffic_ratio = vehicles / total_vehicles
                
                # Calculate density factor
                density_factor = min(vehicles / capacity, 1.0) if capacity > 0 else 0
                
                # Dynamic green time calculation
                dynamic_time = base_time + (
                    traffic_ratio * self.optimization_config['vehicle_weight'] * base_time +
                    density_factor * base_time * 0.5
                )
                
                # Apply constraints
                green_time = max(
                    self.optimization_config['min_green_time'],
                    min(dynamic_time, self.optimization_config['max_green_time'])
                )
            else:
                green_time = base_time
            
            green_times[road_id] = int(green_time)
        
        return green_times

    def update_gui_loop(self):
        """Update GUI with current status"""
        while self.system_running:
            try:
                self.update_road_status()
                self.update_statistics()
                time.sleep(1)
            except Exception as e:
                print(f"❌ GUI update error: {e}")
                time.sleep(2)

    def update_road_status(self):
        """Update road status displays"""
        for road_id, road in self.roads.items():
            if road_id in self.road_status_widgets:
                widgets = self.road_status_widgets[road_id]
                
                # Update vehicle count
                current_time = time.strftime("%H:%M:%S")
                color = 'blue' if road.current_vehicle_count > 0 else 'gray'
                widgets['vehicles'].config(
                    text=f"{road.current_vehicle_count}",
                    fg=color
                )
                
                # Update light status
                controller_road = self.controller.roads.get(road_id, {})
                current_light = controller_road.get('current_light', 'red')
                
                light_colors = {
                    'green': ('🟢 GREEN', 'green'),
                    'yellow': ('🟡 YELLOW', 'orange'), 
                    'red': ('🔴 RED', 'red')
                }
                
                light_text, light_color = light_colors.get(current_light, ('❓ UNKNOWN', 'black'))
                widgets['light'].config(text=light_text, fg=light_color)
                
                # Update green time
                allocated_time = controller_road.get('allocated_green_time', 15)
                widgets['green_time'].config(text=f"{allocated_time}s")
                
                # Update emergency status
                if road.emergency_active:
                    widgets['emergency'].config(text="🚨 ACTIVE", fg='red')
                else:
                    widgets['emergency'].config(text="✅ Clear", fg='green')
                
                # Update status
                status_color = 'green' if self.system_running else 'gray'
                widgets['status'].config(
                    text=f"📹 Active ({current_time})" if self.system_running else "📹 Stopped",
                    fg=status_color
                )

    def update_statistics(self):
        """Update system statistics"""
        try:
            stats = self.database.get_system_statistics()
            
            self.stats_labels['total_vehicles'].config(text=f"{stats.get('total_vehicles', 0)}")
            self.stats_labels['emergency_vehicles'].config(text=f"{stats.get('emergency_count', 0)}")
            
            # Calculate uptime
            uptime_seconds = time.time() - self.start_time
            uptime_minutes = int(uptime_seconds // 60)
            self.stats_labels['uptime'].config(text=f"{uptime_minutes} min")
            
            # Detection accuracy
            accuracy = getattr(self.detector, 'detection_accuracy', 95)
            self.stats_labels['accuracy'].config(text=f"{accuracy}%")
            
        except Exception as e:
            print(f"❌ Statistics update error: {e}")

    def manual_emergency_override(self):
        """Manual emergency override with proper error handling"""
        if not self.system_running:
            messagebox.showwarning("Warning", "System must be running")
            return
        
        # Create dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Emergency Override")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Select road for emergency override:", font=('Arial', 12)).pack(pady=10)
        
        road_var = tk.StringVar()
        
        # List registered roads only
        registered_roads = []
        for road_id, road in self.roads.items():
            if road_id in self.controller.roads:
                registered_roads.append((road_id, road.name))
        
        if not registered_roads:
            tk.Label(dialog, text="❌ No roads available", fg='red').pack(pady=10)
            ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=5)
            return
        
        for road_id, road_name in registered_roads:
            ttk.Radiobutton(
                dialog, 
                text=f"{road_name} ({road_id})", 
                variable=road_var, 
                value=road_id
            ).pack(pady=2)
        
        def activate_override():
            selected_road = road_var.get()
            if selected_road and selected_road in self.controller.roads:
                try:
                    success = self.controller.activate_emergency_override(selected_road, ['manual_override'])
                    if success:
                        road_name = self.roads[selected_road].name
                        self.log_emergency(f"🚨 MANUAL OVERRIDE: {road_name}")
                        messagebox.showinfo("Success", f"Emergency override activated for {road_name}")
                        dialog.destroy()
                    else:
                        messagebox.showerror("Error", "Failed to activate emergency override")
                except Exception as e:
                    print(f"❌ Manual override error: {e}")
                    messagebox.showerror("Error", f"Override failed: {e}")
            else:
                messagebox.showwarning("Warning", "Please select a road")
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="Activate Override", command=activate_override).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def test_detection(self):
        """Test detection on all roads"""
        if not self.roads:
            messagebox.showinfo("Info", "No roads available for testing")
            return
        
        print("\n🧪 TESTING DETECTION ON ALL ROADS")
        print("=" * 50)
        
        results = []
        for road_id, road in self.roads.items():
            try:
                print(f"Testing {road.name}...")
                vehicle_count, has_emergency, details = road.get_current_traffic_condition()
                
                result = f"{road.name}: {vehicle_count} vehicles, Emergency: {has_emergency}"
                results.append(result)
                print(f"✅ {result}")
                
                if details:
                    for detail in details:
                        if detail:
                            vehicle_type = detail.get('class_name', 'unknown')
                            confidence = detail.get('confidence', 0.0)
                            print(f"   - {vehicle_type}: {confidence:.2f}")
                
            except Exception as e:
                result = f"{road.name}: ERROR - {e}"
                results.append(result)
                print(f"❌ {result}")
        
        # Show results in dialog
        result_dialog = tk.Toplevel(self.root)
        result_dialog.title("Detection Test Results")
        result_dialog.geometry("500x400")
        
        text_widget = tk.Text(result_dialog, wrap=tk.WORD, font=('Courier', 10))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text_widget.insert(tk.END, "🧪 Detection Test Results\n")
        text_widget.insert(tk.END, "=" * 30 + "\n\n")
        
        for result in results:
            text_widget.insert(tk.END, f"• {result}\n")
        
        text_widget.config(state=tk.DISABLED)
        
        ttk.Button(result_dialog, text="Close", command=result_dialog.destroy).pack(pady=5)

    def debug_system_status(self):
        """Debug system status"""
        print("\n" + "="*60)
        print("🔧 SYSTEM DEBUG STATUS")
        print("="*60)
        
        print(f"System running: {self.system_running}")
        print(f"Roads in system: {len(self.roads)}")
        print(f"Roads in controller: {len(self.controller.roads)}")
        print(f"Controller emergency active: {self.controller.emergency_override_active}")
        
        print("\n🛣️  Road Status:")
        for road_id, road in self.roads.items():
            registered = "✅" if road_id in self.controller.roads else "❌"
            controller_data = self.controller.roads.get(road_id, {})
            print(f"   {registered} {road.name} ({road_id}):")
            print(f"      Vehicles: {road.current_vehicle_count}")
            print(f"      Emergency: {road.emergency_active}")
            print(f"      Controller light: {controller_data.get('current_light', 'unknown')}")
            print(f"      Video path: {road.video_path}")
            print(f"      Video exists: {os.path.exists(road.video_path)}")
        
        print("\n🚦 Controller Status:")
        status = self.controller.get_system_status()
        print(f"   Emergency override: {status.get('emergency_override_active', False)}")
        print(f"   Current green road: {status.get('current_green_road', 'None')}")
        
        print("="*60)

    def log_emergency(self, message):
        """Log emergency message"""
        if self.emergency_log:
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_message = f"[{timestamp}] {message}\n"
            
            self.emergency_log.insert(tk.END, log_message)
            self.emergency_log.see(tk.END)
            
            # Keep only last 50 lines
            lines = self.emergency_log.get("1.0", tk.END).split('\n')
            if len(lines) > 50:
                self.emergency_log.delete("1.0", f"{len(lines)-50}.0")

    def run(self):
        """Run the traffic management system"""
        print("🖥️  Starting Traffic Management GUI...")
        self.setup_gui()
        self.root.mainloop()

    def cleanup(self):
        """Cleanup system resources"""
        try:
            self.system_running = False
            
            # Cleanup roads
            for road in self.roads.values():
                if hasattr(road, 'cleanup'):
                    road.cleanup()
            
            # Close database
            if hasattr(self.database, 'close'):
                self.database.close()
                
            print("🧹 System cleanup completed")
        except Exception as e:
            print(f"❌ Cleanup error: {e}")

def main():
    """Main application entry point"""
    print("🚦 INTELLIGENT TRAFFIC MANAGEMENT SYSTEM")
    print("=" * 50)
    print("🎯 Features:")
    print("   • Automatic vehicle counting from videos")
    print("   • Dynamic traffic light optimization")
    print("   • Emergency vehicle priority")
    print("   • Real-time monitoring dashboard")
    print("=" * 50)
    
    # Check required files
    required_files = ['road.py', 'traffic_controller.py', 'database.py', 'detection.py']
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print(f"❌ Missing required files: {missing_files}")
        print("Please ensure all project files are in the same directory")
        return
    
    # Check for video files
    video_paths = [
        "samples/video2.mp4", "samples/video3.mp4", 
        "samples/video5.mp4", "samples/traffic_video.mp4"
    ]
    
    missing_videos = [v for v in video_paths if not os.path.exists(v)]
    if missing_videos:
        print(f"⚠️  Warning: Missing video files: {missing_videos}")
        print("System will continue but affected roads won't be monitored")
    
    # Check for AI model
    if not os.path.exists("best.pt"):
        print("⚠️  Warning: best.pt not found - using standard YOLO model")
    
    try:
        # Initialize and run system
        system = TrafficManagementSystem()
        
        # Setup cleanup on exit
        import atexit
        atexit.register(system.cleanup)
        
        # Run the system
        system.run()
        
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
    except Exception as e:
        print(f"❌ System error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

