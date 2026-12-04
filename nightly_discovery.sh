#!/bin/bash

##############################################################################
# Nightly Discovery Script
# Runs automatic scholarship discovery every night
# Discovers from 20+ countries, updates existing, adds new scholarships
##############################################################################

set -e  # Exit on error

# Warna untuk logging
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
WORK_DIR="$HOME/Scholarship-Intelligence-Agent"
LOG_DIR="$HOME/scholarship_logs"
DATE=$(date +%Y%m%d_%H%M%S)
LOG_FILE="$LOG_DIR/nightly_discovery_$DATE.log"
BACKUP_DIR="$HOME/scholarship_backups"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$BACKUP_DIR"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')] ✅ $1${NC}" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ❌ $1${NC}" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')] ℹ️  $1${NC}" | tee -a "$LOG_FILE"
}

# Start
log "════════════════════════════════════════════════════════════════"
log "🌙 NIGHTLY SCHOLARSHIP DISCOVERY STARTED"
log "════════════════════════════════════════════════════════════════"

cd "$WORK_DIR" || exit 1

# Step 1: Backup database
log_info "Step 1: Backing up database..."
python3 -m scholarship_agent backup >> "$LOG_FILE" 2>&1
if [ $? -eq 0 ]; then
    log_success "Database backup created"
else
    log_error "Backup failed, but continuing..."
fi

# Step 2: Check current stats
log_info "Step 2: Checking current statistics..."
BEFORE_COUNT=$(python3 -m scholarship_agent stats 2>/dev/null | grep -o '"opportunities": [0-9]*' | grep -o '[0-9]*')
log "Current scholarships: $BEFORE_COUNT"

# Step 3: Discovery - Priority Countries (High Value)
log_info "Step 3: Discovering from priority countries..."

PRIORITY_COUNTRIES="ID,JP,KR,CN,TW,HK,SG,MY,TH,VN,PH,AU,NZ,GB,DE,FR,NL,BE,SE,NO,DK,FI,CH,AT,IT,ES,PT,US,CA"

log "Starting discovery for: $PRIORITY_COUNTRIES"

python3 -m scholarship_agent discover \
    --countries "$PRIORITY_COUNTRIES" \
    --levels bachelor,master,phd,postdoc \
    --max-links 25 \
    >> "$LOG_FILE" 2>&1

if [ $? -eq 0 ]; then
    log_success "Priority countries discovery completed"
else
    log_error "Priority discovery failed, but continuing..."
fi

# Step 4: Adapter-based discovery (Official sources)
log_info "Step 4: Running adapter-based discovery..."

# DAAD (Germany)
log "Discovering DAAD scholarships..."
python3 -m scholarship_agent adapter daad >> "$LOG_FILE" 2>&1 || log_error "DAAD adapter failed"

# Erasmus Mundus
log "Discovering Erasmus Mundus..."
python3 -m scholarship_agent adapter erasmus_mundus >> "$LOG_FILE" 2>&1 || log_error "Erasmus adapter failed"

# EURAXESS
log "Discovering EURAXESS..."
python3 -m scholarship_agent adapter euraxess >> "$LOG_FILE" 2>&1 || log_error "EURAXESS adapter failed"

# Campus France
log "Discovering Campus France..."
python3 -m scholarship_agent adapter campusfrance >> "$LOG_FILE" 2>&1 || log_error "Campus France adapter failed"

log_success "Adapter-based discovery completed"

# Step 5: Refresh existing records
log_info "Step 5: Refreshing existing scholarship records..."
python3 -m scholarship_agent refresh >> "$LOG_FILE" 2>&1
if [ $? -eq 0 ]; then
    log_success "Refresh completed"
else
    log_error "Refresh failed"
fi

# Step 6: Verify new records
log_info "Step 6: Running verification check..."
python3 -m scholarship_agent check >> "$LOG_FILE" 2>&1 || log "Check completed with warnings"

# Step 7: Get final stats
log_info "Step 7: Collecting final statistics..."
AFTER_COUNT=$(python3 -m scholarship_agent stats 2>/dev/null | grep -o '"opportunities": [0-9]*' | grep -o '[0-9]*')
NEW_COUNT=$((AFTER_COUNT - BEFORE_COUNT))

log "════════════════════════════════════════════════════════════════"
log_success "🎉 NIGHTLY DISCOVERY COMPLETED!"
log "════════════════════════════════════════════════════════════════"
log "Scholarships before: $BEFORE_COUNT"
log "Scholarships after: $AFTER_COUNT"
log "New scholarships: $NEW_COUNT"
log "Log file: $LOG_FILE"
log "════════════════════════════════════════════════════════════════"

# Step 8: Generate summary report
SUMMARY_FILE="$LOG_DIR/summary_$DATE.json"
python3 << PYEOF > "$SUMMARY_FILE"
import json
from datetime import datetime

summary = {
    "date": "$DATE",
    "timestamp": datetime.now().isoformat(),
    "before_count": $BEFORE_COUNT,
    "after_count": $AFTER_COUNT,
    "new_scholarships": $NEW_COUNT,
    "log_file": "$LOG_FILE",
    "status": "success"
}

print(json.dumps(summary, indent=2))
PYEOF

log_info "Summary report: $SUMMARY_FILE"

# Step 9: Cleanup old logs (keep last 30 days)
log_info "Cleaning up old logs..."
find "$LOG_DIR" -name "nightly_discovery_*.log" -mtime +30 -delete
find "$LOG_DIR" -name "summary_*.json" -mtime +30 -delete
log_success "Old logs cleaned up"

# Step 10: Send notification (optional - requires mail setup)
if command -v mail &> /dev/null; then
    echo "Nightly discovery completed. New scholarships: $NEW_COUNT. Total: $AFTER_COUNT" | \
        mail -s "Scholarship Discovery Report - $DATE" "sulaemanfc48@gmail.com" || true
fi

log "✅ All done! Check $LOG_FILE for details."
exit 0
