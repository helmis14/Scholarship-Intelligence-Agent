#!/bin/bash
# Start Scholarship Intelligence Agent Server

set -euo pipefail

echo "════════════════════════════════════════════════════════════════"
echo "    🎓 SCHOLARSHIP INTELLIGENCE AGENT SERVER"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Default configuration
DATA_DIR="${SCHOLAR_DATA_DIR:-/tmp/demo-47}"
HOST="${SCHOLAR_HOST:-0.0.0.0}"
PORT="${SCHOLAR_PORT:-9000}"

# Check if port is available
check_port() {
    lsof -ti:$1 > /dev/null 2>&1
    return $?
}

# Find available port
if check_port $PORT; then
    echo "⚠️  Port $PORT is in use, trying alternatives..."
    for ALT_PORT in 9001 9876 7000 7001 8765; do
        if ! check_port $ALT_PORT; then
            PORT=$ALT_PORT
            echo "✓ Using port $PORT"
            break
        fi
    done
    
    if check_port $PORT; then
        echo "❌ No available ports found!"
        echo ""
        echo "Ports in use:"
        for p in 9000 9001 9876 7000 7001 8765; do
            if check_port $p; then
                echo "  Port $p: in use"
            fi
        done
        echo ""
        echo "To free a port:"
        echo "  lsof -i :9000"
        echo "  kill \$(lsof -ti:9000)"
        exit 1
    fi
else
    echo "✓ Port $PORT is available"
fi

echo ""
echo "Configuration:"
echo "  Data directory: $DATA_DIR"
echo "  Host: $HOST"
echo "  Port: $PORT"
echo ""

# Build demo catalog if not exists
if [ ! -d "$DATA_DIR" ]; then
    echo "Building demo catalog..."
    if [ -f "tests/build_demo_catalog.py" ]; then
        python3 tests/build_demo_catalog.py "$DATA_DIR" heldout_x heldout_w \
          --readings ~/.scholar_check/reading_haiku.json 2>/dev/null || \
        python3 tests/build_demo_catalog.py "$DATA_DIR" heldout_x heldout_w 2>/dev/null || \
        echo "⚠️  Demo catalog build skipped (optional)"
    fi
    echo ""
fi

echo "════════════════════════════════════════════════════════════════"
echo "Starting server..."
echo ""
echo "Access at: http://localhost:$PORT"
echo ""
echo "Press Ctrl+C to stop"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Start server
SCHOLAR_DATA_DIR="$DATA_DIR" python3 -m scholarship_agent serve \
  --host "$HOST" --port "$PORT"
