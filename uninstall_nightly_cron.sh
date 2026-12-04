#!/bin/bash

##############################################################################
# Uninstall Nightly Discovery Cron Job
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🗑️  UNINSTALL NIGHTLY DISCOVERY"
echo "════════════════════════════════════════════════════════════════"
echo ""

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}Current cron jobs:${NC}"
crontab -l 2>/dev/null | grep "nightly_discovery" || echo "No nightly discovery cron found"
echo ""

read -p "Remove nightly discovery cron job? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Uninstall cancelled."
    exit 0
fi

# Backup
crontab -l > /tmp/crontab_backup_$(date +%Y%m%d_%H%M%S).txt 2>/dev/null || true

# Remove nightly discovery cron
crontab -l 2>/dev/null | grep -v "nightly_discovery.sh" | crontab -

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Nightly discovery cron job removed${NC}"
    echo ""
    echo "Remaining cron jobs:"
    crontab -l 2>/dev/null | grep -v "^#" | grep -v "^$" || echo "No cron jobs"
else
    echo -e "${RED}❌ Failed to remove cron job${NC}"
    exit 1
fi
