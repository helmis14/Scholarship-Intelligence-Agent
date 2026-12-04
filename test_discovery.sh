#!/bin/bash

##############################################################################
# Test Discovery Script
# Run manual discovery to test before setting up nightly automation
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🧪 TEST DISCOVERY - Quick Test"
echo "════════════════════════════════════════════════════════════════"
echo ""

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

cd ~/Scholarship-Intelligence-Agent

echo -e "${BLUE}📊 Current statistics:${NC}"
python3 -m scholarship_agent stats | grep -E "opportunities|verified" | head -5
echo ""

echo -e "${YELLOW}🔍 Running quick test discovery...${NC}"
echo "   Testing: Indonesia, Japan, Korea (5 minutes)"
echo ""

BEFORE=$(python3 -m scholarship_agent stats 2>/dev/null | grep -o '"opportunities": [0-9]*' | grep -o '[0-9]*')
echo "Scholarships before: $BEFORE"
echo ""

# Quick test discovery
python3 -m scholarship_agent discover \
    --countries ID,JP,KR \
    --levels master,phd \
    --max-links 10 \
    --no-sitemaps

AFTER=$(python3 -m scholarship_agent stats 2>/dev/null | grep -o '"opportunities": [0-9]*' | grep -o '[0-9]*')
NEW=$((AFTER - BEFORE))

echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "${GREEN}✅ TEST COMPLETED!${NC}"
echo "════════════════════════════════════════════════════════════════"
echo "Scholarships before: $BEFORE"
echo "Scholarships after: $AFTER"
echo "New scholarships: $NEW"
echo ""

if [ $NEW -gt 0 ]; then
    echo -e "${GREEN}✅ Discovery working! Ready for nightly automation.${NC}"
    echo ""
    echo "Install nightly cron:"
    echo "  ./install_nightly_cron.sh"
else
    echo -e "${YELLOW}⚠️  No new scholarships found (might be duplicates or already discovered)${NC}"
fi
