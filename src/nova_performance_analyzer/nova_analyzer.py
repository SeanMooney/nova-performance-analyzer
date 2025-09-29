#!/usr/bin/env python3
"""
Nova Performance Analyzer - Enhanced analysis of Nova memory and CPU usage
across eventlet vs threaded execution modes with dynamic phase detection.
"""

import json
import sys
from datetime import datetime
from collections import defaultdict
import statistics

class NovaAnalyzer:
    def __init__(self, data_file):
        self.data_file = data_file
        self.data = []
        self.phases = {}
        
        # Nova process patterns to identify different components
        self.nova_patterns = {
            "nova-api": ["nova-api"],
            "nova-scheduler": ["nova-scheduler"],
            "nova-conductor": ["nova-conductor"],
            "nova-compute": ["nova-compute"],
            "nova-novncproxy": ["nova-novncproxy"],
            "nova-manage": ["nova-manage"],
        }
        
    def load_data(self):
        """Load the converted JSON data."""
        print("Loading performance data...")
        with open(self.data_file, 'r') as f:
            for line in f:
                try:
                    self.data.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        
        print(f"Loaded {len(self.data)} time samples")
        
    def detect_phases(self):
        """Automatically detect test phases based on Nova process activity."""
        print("Detecting test phases based on Nova process activity...")
        
        phase_data = []
        for record in self.data:
            timestamp = record['timestamp']
            nova_processes = [p for p in record.get('PRM', []) 
                            if any(pattern in p.get('cmd', '').lower() 
                                 for patterns in self.nova_patterns.values() 
                                 for pattern in patterns)]
            
            # Calculate total Nova memory usage and process count
            total_rss = sum(p.get('rmem', 0) for p in nova_processes)
            process_count = len(nova_processes)
            active_processes = len([p for p in nova_processes if p.get('rmem', 0) > 0])
            
            phase_data.append({
                'timestamp': timestamp,
                'datetime': datetime.fromtimestamp(timestamp),
                'total_rss': total_rss,
                'process_count': process_count,
                'active_processes': active_processes,
                'nova_processes': nova_processes
            })
        
        # Sort by timestamp
        phase_data.sort(key=lambda x: x['timestamp'])
        
        # Detect phase boundaries based on activity patterns
        self.phases = self._classify_phases(phase_data)
        
        print(f"Detected {len(self.phases)} phases:")
        for phase_name, phase_info in self.phases.items():
            start_time = datetime.fromtimestamp(phase_info['start']).strftime('%H:%M:%S')
            end_time = datetime.fromtimestamp(phase_info['end']).strftime('%H:%M:%S')
            duration = phase_info['end'] - phase_info['start']
            print(f"  {phase_name}: {start_time} - {end_time} ({duration:.0f}s)")
    
    def _classify_phases(self, phase_data):
        """Classify time periods into phases based on Nova activity and process patterns."""
        phases = {}
        
        if not phase_data:
            return phases
        
        # Detect eventlet vs threaded mode transitions by examining process command names
        current_phase = None
        phase_start = None
        
        for i, data_point in enumerate(phase_data):
            rss = data_point['total_rss']
            active_procs = data_point['active_processes']
            
            # Check for threading model indicators in process names
            has_threaded_indicator = any(':' in p.get('cmd', '') 
                                        for p in data_point['nova_processes'])
            
            # Determine phase type
            if rss < 1000:  # Less than 1GB total Nova RSS
                phase_type = "baseline"
            elif has_threaded_indicator:
                phase_type = "threaded"
            elif rss > 1000:  # High Nova activity without threading indicators
                phase_type = "eventlet"
            else:
                phase_type = "transition"
            
            # Detect phase transitions
            if current_phase != phase_type:
                # End previous phase
                if current_phase is not None and phase_start is not None:
                    phase_name = self._get_phase_name(current_phase, len(phases) + 1)
                    phases[phase_name] = {
                        'type': current_phase,
                        'start': phase_start,
                        'end': phase_data[i-1]['timestamp'] if i > 0 else data_point['timestamp'],
                        'data_points': [p for p in phase_data 
                                      if phase_start <= p['timestamp'] <= (phase_data[i-1]['timestamp'] if i > 0 else data_point['timestamp'])]
                    }
                
                # Start new phase
                current_phase = phase_type
                phase_start = data_point['timestamp']
        
        # Handle last phase
        if current_phase is not None and phase_start is not None:
            phase_name = self._get_phase_name(current_phase, len(phases) + 1)
            phases[phase_name] = {
                'type': current_phase,
                'start': phase_start,
                'end': phase_data[-1]['timestamp'],
                'data_points': [p for p in phase_data 
                              if phase_start <= p['timestamp'] <= phase_data[-1]['timestamp']]
            }
        
        return phases
    
    def _get_phase_name(self, phase_type, counter):
        """Generate descriptive phase names."""
        if phase_type == "baseline":
            return f"Phase {counter} (Baseline/Idle)"
        elif phase_type == "eventlet":
            return f"Phase {counter} (Eventlet Test)"
        elif phase_type == "threaded":
            return f"Phase {counter} (Threaded Test)"
        else:
            return f"Phase {counter} (Transition)"
    
    def analyze_nova_processes(self):
        """Analyze Nova process memory usage across all phases."""
        print("Analyzing Nova process memory usage...")
        
        analysis = {}
        
        for phase_name, phase_info in self.phases.items():
            phase_analysis = defaultdict(list)
            
            for data_point in phase_info['data_points']:
                # Group processes by Nova component
                for nova_type, patterns in self.nova_patterns.items():
                    matching_procs = [p for p in data_point['nova_processes']
                                    if any(pattern in p.get('cmd', '').lower() 
                                         for pattern in patterns)]
                    
                    if matching_procs:
                        # Sum RSS across all instances of this component
                        total_rss = sum(p.get('rmem', 0) for p in matching_procs)
                        total_vmem = sum(p.get('vmem', 0) for p in matching_procs)
                        cpu_time = sum(p.get('utime', 0) + p.get('stime', 0) for p in matching_procs)
                        
                        phase_analysis[nova_type].append({
                            'rss': total_rss,
                            'vmem': total_vmem, 
                            'cpu_time': cpu_time,
                            'process_count': len(matching_procs),
                            'timestamp': data_point['timestamp']
                        })
            
            analysis[phase_name] = phase_analysis
        
        return analysis
    
    def calculate_statistics(self, data_list, metric):
        """Calculate statistics for a list of data points."""
        if not data_list:
            return {"avg": 0, "min": 0, "max": 0, "median": 0}
        
        values = [d[metric] for d in data_list if d[metric] > 0]
        if not values:
            return {"avg": 0, "min": 0, "max": 0, "median": 0}
        
        return {
            "avg": statistics.mean(values),
            "min": min(values),
            "max": max(values),
            "median": statistics.median(values)
        }
    
    def generate_report(self):
        """Generate comprehensive Nova performance report."""
        print("\\n" + "="*80)
        print("NOVA PERFORMANCE ANALYSIS REPORT - EVENTLET vs THREADED")
        print("="*80)
        
        analysis = self.analyze_nova_processes()
        
        # Phase-by-phase analysis
        for phase_name, phase_data in analysis.items():
            phase_info = self.phases[phase_name]
            duration = phase_info['end'] - phase_info['start']
            
            print(f"\\n{'='*60}")
            print(f"{phase_name.upper()} - Duration: {duration:.0f}s")
            print(f"{'='*60}")
            
            if not phase_data:
                print("No Nova processes detected in this phase")
                continue
            
            # Component analysis
            print(f"{'Component':<20} | {'Avg RSS (MB)':<12} | {'Max RSS (MB)':<12} | {'Processes':<10}")
            print("-"*60)
            
            for nova_component, component_data in phase_data.items():
                if component_data:
                    rss_stats = self.calculate_statistics(component_data, 'rss')
                    avg_process_count = statistics.mean([d['process_count'] for d in component_data])
                    
                    print(f"{nova_component:<20} | {rss_stats['avg']/1024:>12.1f} | "
                          f"{rss_stats['max']/1024:>12.1f} | {avg_process_count:>10.1f}")
        
        # Comparative analysis between eventlet and threaded phases
        self._generate_comparative_analysis(analysis)
    
    def _generate_comparative_analysis(self, analysis):
        """Generate comparison between eventlet and threaded phases."""
        print(f"\\n{'='*80}")
        print("EVENTLET vs THREADED COMPARISON")
        print(f"{'='*80}")
        
        # Identify eventlet and threaded phases
        eventlet_phase = None
        threaded_phase = None
        
        for phase_name, phase_info in self.phases.items():
            if "Eventlet" in phase_name:
                eventlet_phase = phase_name
            elif "Threaded" in phase_name:
                threaded_phase = phase_name
        
        if not eventlet_phase or not threaded_phase:
            print("Could not identify both eventlet and threaded phases for comparison")
            return
        
        eventlet_data = analysis[eventlet_phase]
        threaded_data = analysis[threaded_phase]
        
        print(f"\\n{'Component':<20} | {'Eventlet (MB)':<12} | {'Threaded (MB)':<12} | {'Change (%)':<10}")
        print("-"*65)
        
        for component in set(eventlet_data.keys()) | set(threaded_data.keys()):
            eventlet_rss = 0
            threaded_rss = 0
            
            if component in eventlet_data and eventlet_data[component]:
                eventlet_rss = self.calculate_statistics(eventlet_data[component], 'rss')['avg']
            
            if component in threaded_data and threaded_data[component]:
                threaded_rss = self.calculate_statistics(threaded_data[component], 'rss')['avg']
            
            if eventlet_rss > 0:
                change_percent = ((threaded_rss - eventlet_rss) / eventlet_rss) * 100
            else:
                change_percent = float('inf') if threaded_rss > 0 else 0
            
            print(f"{component:<20} | {eventlet_rss/1024:>12.1f} | {threaded_rss/1024:>12.1f} | "
                  f"{change_percent:>+9.1f}%")
        
        # System-level memory comparison
        self._compare_system_memory(eventlet_phase, threaded_phase)
    
    def _compare_system_memory(self, eventlet_phase, threaded_phase):
        """Compare system memory usage between phases."""
        print(f"\\n{'System Memory Analysis':<20}")
        print("-"*40)
        
        for phase_name in [eventlet_phase, threaded_phase]:
            phase_info = self.phases[phase_name]
            
            # Get memory data for this phase
            mem_data = []
            for record in self.data:
                if phase_info['start'] <= record['timestamp'] <= phase_info['end']:
                    mem_info = dict(record.get('MEM', []))
                    if 'available' in mem_info:
                        mem_data.append(mem_info['available'] / 1024)  # Convert to MB
            
            if mem_data:
                avg_available = statistics.mean(mem_data)
                print(f"{phase_name:<20}: {avg_available:>8.1f} MB available")

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 nova_analyzer.py <data_file.json>")
        sys.exit(1)
    
    data_file = sys.argv[1]
    
    try:
        analyzer = NovaAnalyzer(data_file)
        analyzer.load_data()
        analyzer.detect_phases()
        analyzer.generate_report()
        
    except FileNotFoundError:
        print(f"Error: The file '{data_file}' was not found.")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()