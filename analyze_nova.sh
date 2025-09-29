#!/bin/bash
# Complete Nova Performance Analysis Pipeline
# Converts atop binary data and generates eventlet vs threaded comparison report

echo "=== Nova Performance Analysis Pipeline ==="
echo "1. Converting atop binary data to JSON format..."
python3 atop_converter.py atop.bin.new nova_performance_data.json

echo ""
echo "2. Running enhanced Nova performance analysis..."
python3 nova_analyzer.py nova_performance_data.json

echo ""
echo "3. Analysis complete!"
echo "   - Data files: nova_performance_data.json"
echo "   - Original files: atop.bin, atop.bin.new"
echo "   - Tools: atop_converter.py, nova_analyzer.py"