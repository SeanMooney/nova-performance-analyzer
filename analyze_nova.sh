#!/bin/bash
# Complete Nova Performance Analysis Pipeline
# Converts atop binary data and generates eventlet vs threaded comparison report

echo "=== Nova Performance Analysis Pipeline ==="
echo "1. Converting atop binary data to JSON format..."
uv run nova-convert atop.bin.new nova_performance_data.json

echo ""
echo "2. Running enhanced Nova performance analysis..."
uv run nova-analyze nova_performance_data.json

echo ""
echo "3. Analysis complete!"
echo "   - Data files: nova_performance_data.json"
echo "   - Original files: atop.bin, atop.bin.new"
echo "   - Tools: nova-convert, nova-analyze (via uv run)"