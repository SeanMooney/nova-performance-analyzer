# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **system performance analysis tool** for OpenStack Nova components. It analyzes performance data collected from `atop` monitoring logs to compare different threading models (eventlet vs threaded).

## Commands

### Nova Performance Analysis
```bash
./analyze_nova.sh                                        # Complete pipeline: convert + analyze
uv run nova-convert <input.bin> <output.json>          # Convert atop binary to JSON
uv run nova-analyze <data.json>                        # Analyze Nova performance data
```

### Development Commands
```bash
uv sync                    # Install dependencies
uv run mypy nova_analyzer.py atop_converter.py  # Type checking
```

## Architecture

### Data Processing Pipeline
The analysis follows a two-stage pipeline:

1. **`atop_converter.py`** - Binary data extraction:
   - Parses atop binary files using `atop -P PRM,MEM,SWP -r <file>` subprocess
   - Extracts process (PRM), memory (MEM), and swap (SWP) metrics
   - Converts to timestamped JSON records for analysis
   - Key functions: `parse_prm_line()`, `parse_mem_line()`, `parse_swp_line()`

2. **`nova_analyzer.py`** - Performance analysis:
   - `NovaAnalyzer` class with dynamic phase detection
   - Automatically identifies eventlet vs threaded execution phases
   - Tracks Nova components via command name patterns
   - Generates comparative memory and CPU usage reports
   - Key methods: `detect_phases()`, `analyze_nova_processes()`, `generate_report()`

### Nova Process Detection
Monitors OpenStack Nova components by command patterns:
- `nova-api`, `nova-scheduler`, `nova-conductor`
- `nova-compute`, `nova-novncproxy`, `nova-manage`

### Data Flow
```
atop.bin.new → atop_converter.py → JSON records → nova_analyzer.py → Analysis Report
```

## Development Requirements

- **Python 3.13+** (currently using 3.13.7)
- **uv** for dependency management and execution
- **Standard library only** - no runtime dependencies
- **Binary dependency:** `atop` command must be available in PATH
- **Dev dependencies:** MyPy for type checking

## Key Implementation Details

- **Phase Detection**: Dynamic identification of test phases based on Nova process activity patterns
- **Memory Tracking**: RSS memory usage, virtual memory, and swap utilization
- **Statistical Analysis**: Min/max/average calculations with percentage change comparisons
- **Data Format**: Line-delimited JSON output from converter for streaming processing
- **Error Handling**: Graceful handling of malformed atop output lines