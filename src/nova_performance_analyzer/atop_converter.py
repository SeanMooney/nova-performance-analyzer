#!/usr/bin/env python3
"""
ATOP Data Converter - Converts atop binary files to JSON format for Nova analysis.
Extracts PRM (process), MEM (memory), and SWP (swap) data from atop.bin.new files.
"""

import subprocess
import json
import sys
from datetime import datetime

def parse_prm_line(line_parts):
    """Parse a PRM (process) line from atop output."""
    try:
        # PRM format from atop output:
        # PRM hostname timestamp date time interval pid (cmd) state pagesize 
        # vmem rmem vexec vgrow rgrow minflt majflt vlibs vdata vstack vlock vswap 
        # thread_pid thread_flag pmem utime nice priority realtime policy
        
        if len(line_parts) < 18:
            return None
            
        hostname = line_parts[1]
        timestamp = int(line_parts[2])
        date = line_parts[3]
        time = line_parts[4]
        interval = int(line_parts[5])
        pid = int(line_parts[6])
        
        # Extract command name (remove parentheses)
        cmd = line_parts[7].strip('()')
        
        state = line_parts[8]
        pagesize = int(line_parts[9])
        
        # Memory values in KB
        vmem = int(line_parts[10])  # Virtual memory
        rmem = int(line_parts[11])  # Resident memory (RSS)
        vexec = int(line_parts[12])
        vgrow = int(line_parts[13])
        rgrow = int(line_parts[14])
        
        # Page faults
        minflt = int(line_parts[15])
        majflt = int(line_parts[16])
        
        # Memory breakdown
        vlibs = int(line_parts[17])
        vdata = int(line_parts[18])
        vstack = int(line_parts[19])
        vlock = int(line_parts[20]) if len(line_parts) > 20 else 0
        vswap = int(line_parts[21]) if len(line_parts) > 21 else 0
        
        # Process info - corrected field positions based on actual output
        thread_flag = line_parts[22] if len(line_parts) > 22 else 'y'  # 'y' or 'n' 
        
        # Only process main thread entries (thread_flag == 'y') to avoid duplicates
        if thread_flag != 'y':
            return None
            
        pmem = int(line_parts[23]) if len(line_parts) > 23 else 0
        
        # CPU times (in ticks, need to convert to seconds by dividing by 100)
        utime = int(line_parts[24]) if len(line_parts) > 24 else 0
        # Skip stime as it's not present in some formats, use 0 for now
        stime = 0
        
        return {
            "pid": pid,
            "cmd": cmd,
            "state": state,
            "vmem": vmem,
            "rmem": rmem,  # This is RSS - main metric we care about
            "vexec": vexec,
            "vgrow": vgrow,
            "rgrow": rgrow,
            "minflt": minflt,
            "majflt": majflt,
            "vlibs": vlibs,
            "vdata": vdata,
            "vstack": vstack,
            "vlock": vlock,
            "vswap": vswap,
            "pmem": pmem,
            "utime": utime,
            "stime": stime,
            "timestamp": timestamp,
            "interval": interval
        }
    except (ValueError, IndexError) as e:
        # For debugging - comment out in production
        # print(f"Error parsing PRM line: {e}", file=sys.stderr)
        # print(f"Line: {' '.join(line_parts[:10])}...", file=sys.stderr)
        return None

def parse_mem_line(line_parts):
    """Parse a MEM (memory) line from atop output."""
    try:
        # MEM format varies, but key fields are:
        # hostname timestamp date time interval pagesize total available ...
        
        if len(line_parts) < 10:
            return None
            
        timestamp = int(line_parts[2])
        pagesize = int(line_parts[6])
        
        # Memory values in pages, convert to KB
        total = int(line_parts[7]) * pagesize // 1024
        available = int(line_parts[8]) * pagesize // 1024 if len(line_parts) > 8 else 0
        
        return {
            "timestamp": timestamp,
            "total": total,
            "available": available
        }
    except (ValueError, IndexError) as e:
        print(f"Error parsing MEM line: {e}", file=sys.stderr)
        return None

def parse_swp_line(line_parts):
    """Parse a SWP (swap) line from atop output."""
    try:
        # SWP format: hostname timestamp date time interval pagesize total free ...
        
        if len(line_parts) < 9:
            return None
            
        timestamp = int(line_parts[2])
        pagesize = int(line_parts[6])
        
        # Swap values in pages, convert to KB
        total = int(line_parts[7]) * pagesize // 1024
        free = int(line_parts[8]) * pagesize // 1024
        
        return {
            "timestamp": timestamp,
            "total": total,
            "free": free,
            "used": total - free
        }
    except (ValueError, IndexError) as e:
        print(f"Error parsing SWP line: {e}", file=sys.stderr)
        return None

def extract_atop_data(atop_file):
    """Extract data from atop binary file using atop command."""
    atop_path = "/home/smooney/.nix-profile/bin/atop"
    cmd = [atop_path, "-P", "PRM,MEM,SWP", "-r", atop_file]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error running atop command: {e}", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        return None

def convert_to_json_format(atop_output):
    """Convert atop text output to JSON format compatible with existing analysis."""
    
    # Group data by timestamp
    timestamp_data = {}
    
    lines = atop_output.strip().split('\n')
    
    for line in lines:
        if not line.strip() or line.startswith('RESET') or line.startswith('SEP'):
            continue
            
        parts = line.strip().split()
        if len(parts) < 3:
            continue
            
        line_type = parts[0]
        
        if line_type == "PRM":
            proc_data = parse_prm_line(parts)
            if proc_data:
                timestamp = proc_data['timestamp']
                
                if timestamp not in timestamp_data:
                    timestamp_data[timestamp] = {
                        "host": parts[1],
                        "timestamp": timestamp,
                        "elapsed": proc_data['interval'],
                        "PRM": [],
                        "MEM": [],
                        "SWP": []
                    }
                
                timestamp_data[timestamp]["PRM"].append(proc_data)
                
        elif line_type == "MEM":
            mem_data = parse_mem_line(parts)
            if mem_data:
                timestamp = mem_data['timestamp']
                
                if timestamp not in timestamp_data:
                    timestamp_data[timestamp] = {
                        "host": parts[1],
                        "timestamp": timestamp,
                        "elapsed": 0,
                        "PRM": [],
                        "MEM": [],
                        "SWP": []
                    }
                
                # Convert to format expected by existing code
                timestamp_data[timestamp]["MEM"] = [
                    ("total", mem_data["total"]),
                    ("available", mem_data["available"])
                ]
                
        elif line_type == "SWP":
            swp_data = parse_swp_line(parts)
            if swp_data:
                timestamp = swp_data['timestamp']
                
                if timestamp not in timestamp_data:
                    timestamp_data[timestamp] = {
                        "host": parts[1], 
                        "timestamp": timestamp,
                        "elapsed": 0,
                        "PRM": [],
                        "MEM": [],
                        "SWP": []
                    }
                
                # Convert to format expected by existing code  
                timestamp_data[timestamp]["SWP"] = [
                    ("total", swp_data["total"]),
                    ("free", swp_data["free"])
                ]
    
    # Convert to list of JSON objects, sorted by timestamp
    json_data = []
    for timestamp in sorted(timestamp_data.keys()):
        json_data.append(timestamp_data[timestamp])
    
    return json_data

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 atop_converter.py <atop.bin.new> <output.json>")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    print(f"Extracting data from {input_file}...")
    atop_output = extract_atop_data(input_file)
    
    if not atop_output:
        print("Failed to extract atop data")
        sys.exit(1)
    
    print("Converting to JSON format...")
    json_data = convert_to_json_format(atop_output)
    
    print(f"Writing {len(json_data)} timestamped records to {output_file}...")
    
    with open(output_file, 'w') as f:
        for record in json_data:
            json.dump(record, f, separators=(',', ':'))
            f.write('\n')
    
    print(f"Conversion complete! Found {len(json_data)} time samples.")
    
    # Print some statistics
    nova_processes = set()
    total_processes = 0
    
    for record in json_data:
        for proc in record.get("PRM", []):
            total_processes += 1
            if "nova" in proc.get("cmd", "").lower():
                nova_processes.add(proc["cmd"])
    
    print(f"Total process records: {total_processes}")
    print(f"Nova processes found: {sorted(nova_processes)}")

if __name__ == "__main__":
    main()