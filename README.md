# Nova Performance Analyzer

A system performance analysis tool for OpenStack Nova components that analyzes performance data collected from `atop` monitoring logs to compare eventlet vs threaded execution models.

## Features

- **Binary Data Conversion**: Converts atop binary files to JSON format for analysis
- **Dynamic Phase Detection**: Automatically identifies eventlet vs threaded test periods
- **Nova Component Tracking**: Monitors key OpenStack Nova services (api, scheduler, conductor, compute, etc.)
- **Memory Analysis**: Tracks RSS memory usage, virtual memory, and swap utilization
- **Statistical Analysis**: Provides min/max/average calculations with percentage change comparisons
- **Automated Pipeline**: Complete analysis workflow from raw atop data to comparative reports

## Installation

This project uses [uv](https://docs.astral.sh/uv/) for dependency management and follows the modern Python package structure with a `src/` layout.

### Local Development

For local development, clone the repository and use uv:

```bash
git clone https://github.com/SeanMooney/nova-performance-analyzer.git
cd nova-performance-analyzer
uv sync

# Run tools locally during development
uv run nova-convert atop.bin.new data.json
uv run nova-analyze data.json

# Or use the complete pipeline
./analyze_nova.sh
```

### Published Package

Once published, you can run the tools directly using `uvx`:

```bash
# Run the converter
uvx nova-performance-analyzer nova-convert atop.bin.new data.json

# Run the analyzer
uvx nova-performance-analyzer nova-analyze data.json
```

## Usage

### Complete Analysis Pipeline

The easiest way to run the analysis is using the provided script:

```bash
./analyze_nova.sh
```

This will:
1. Convert `atop.bin.new` to JSON format
2. Run the performance analysis
3. Generate a comparative report

### Individual Tools

**Convert atop binary data:**
```bash
# Local development
uv run nova-convert <input.bin> <output.json>

# Published package
uvx nova-performance-analyzer nova-convert <input.bin> <output.json>
```

**Analyze performance data:**
```bash
# Local development
uv run nova-analyze <data.json>

# Published package
uvx nova-performance-analyzer nova-analyze <data.json>
```

## Requirements

- **Python 3.13+**
- **atop command** available in PATH
- **Input data**: atop binary files (e.g., `atop.bin.new`)

## Data Flow

```
atop.bin → nova-convert → JSON records → nova-analyze → Analysis Report
```

## Nova Components Monitored

- `nova-api` - OpenStack Compute API service
- `nova-scheduler` - Instance scheduling service
- `nova-conductor` - Database interaction service
- `nova-compute` - Hypervisor management service
- `nova-novncproxy` - VNC proxy service
- `nova-manage` - Administrative commands

## Output

The analyzer generates detailed reports showing:

- Memory usage patterns during eventlet vs threaded execution
- Statistical summaries (min/max/average) for each Nova component
- Percentage change comparisons between execution models
- System-level memory and swap utilization

## Development

### Type Checking

```bash
uv run mypy src/nova_performance_analyzer/
```

### Building

```bash
uv build  # Creates source distribution and wheel
```

### Project Structure

```
nova-performance-analyzer/
├── src/nova_performance_analyzer/
│   ├── __init__.py
│   ├── atop_converter.py     # Extracts PRM/MEM/SWP data from atop binaries
│   └── nova_analyzer.py      # Performance analysis with dynamic phase detection
├── analyze_nova.sh           # Complete analysis pipeline script
├── pyproject.toml           # Project configuration and build system
└── README.md
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request