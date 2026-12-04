#!/bin/bash

##############################################################################
# Install Nightly Discovery Cron Job
# Sets up automatic scholarship discovery every night at 2 AM
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🌙 INSTALL NIGHTLY DISCOVERY AUTOMATION"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Warna
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_PATH="$HOME/Scholarship-Intelligence-Agent/nightly_discovery.sh"

# Check if script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo -e "${RED}❌ Script not found: $SCRIPT_PATH${NC}"
    exit 1
fi

# Make sure script is executable
chmod +x "$SCRIPT_PATH"

echo -e "${BLUE}📋 Cron job akan disetup dengan schedule:${NC}"
echo ""
echo "   Waktu: 02:00 AM setiap hari"
echo "   Script: $SCRIPT_PATH"
echo "   Log: ~/scholarship_logs/nightly_discovery_*.log"
echo ""
echo -e "${YELLOW}⚠️  Discovery akan menambah beasiswa dari:${NC}"
echo "   • 29 negara prioritas"
echo "   • DAAD, Erasmus Mundus, EURAXESS, Campus France"
echo "   • Estimasi waktu: 1-2 jam"
echo "   • Estimasi tambahan: 50-200 beasiswa/malam"
echo ""

read -p "Install cron job? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Installation cancelled."
    exit 0
fi

echo ""
echo -e "${BLUE}📝 Installing cron job...${NC}"

# Backup existing crontab
crontab -l > /tmp/crontab_backup_$(date +%Y%m%d_%H%M%S).txt 2>/dev/null || true

# Remove old scholarship discovery cron if exists
crontab -l 2>/dev/null | grep -v "nightly_discovery.sh" > /tmp/crontab_new.txt || true

# Add new cron job
# Run at 2 AM every day
echo "0 2 * * * $SCRIPT_PATH >> $HOME/scholarship_logs/nightly_cron.log 2>&1" >> /tmp/crontab_new.txt

# Install new crontab
crontab /tmp/crontab_new.txt

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Cron job installed successfully!${NC}"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo -e "${GREEN}✅ INSTALLATION COMPLETE!${NC}"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    echo -e "${BLUE}📋 Cron job details:${NC}"
    echo "   Schedule: Every day at 2:00 AM"
    echo "   Script: $SCRIPT_PATH"
    echo "   Log: ~/scholarship_logs/nightly_cron.log"
    echo ""
    echo -e "${BLUE}📊 Expected results:${NC}"
    echo "   • 50-200 new scholarships per night"
    echo "   • Updated deadlines"
    echo "   • Verified existing records"
    echo "   • Auto backup before discovery"
    echo ""
    echo -e "${YELLOW}📋 Useful commands:${NC}"
    echo ""
    echo "   # View current cron jobs:"
    echo "   crontab -l"
    echo ""
    echo "   # View last discovery log:"
    echo "   tail -100 ~/scholarship_logs/nightly_discovery_*.log | tail -100"
    echo ""
    echo "   # Test script manually:"
    echo "   $SCRIPT_PATH"
    echo ""
    echo "   # Uninstall cron job:"
    echo "   crontab -l | grep -v nightly_discovery | crontab -"
    echo ""
    echo -e "${GREEN}🌙 Nightly discovery will run automatically at 2 AM!${NC}"
    echo ""
else
    echo -e "${RED}❌ Failed to install cron job${NC}"
    exit 1
fi

# Show current crontab
echo -e "${BLUE}📋 Current crontab:${NC}"
crontab -l | grep -v "^#" | grep -v "^$"
echo ""

# Cleanup
rm -f /tmp/crontab_new.txt
