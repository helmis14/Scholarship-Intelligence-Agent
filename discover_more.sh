#!/bin/bash

##############################################################################
# Script untuk Discovery Beasiswa Lebih Banyak
# Target: 1000+ beasiswa dari negara-negara prioritas
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🔍 SCHOLARSHIP DISCOVERY - Cari Beasiswa Lebih Banyak"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Warna
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

cd ~/Scholarship-Intelligence-Agent

echo -e "${BLUE}📊 Status saat ini:${NC}"
python3 -m scholarship_agent stats | grep -E "opportunities|verified" | head -5
echo ""

echo -e "${YELLOW}🎯 Target Discovery:${NC}"
echo "   • Indonesia (ID) - Master & PhD"
echo "   • Jepang (JP) - Master & PhD"  
echo "   • Korea (KR) - Master & PhD"
echo "   • Australia (AU) - Master & PhD"
echo "   • Jerman (DE) - Master & PhD"
echo "   • Inggris (GB) - Master & PhD"
echo "   • Belanda (NL) - Master & PhD"
echo "   • Singapura (SG) - Master & PhD"
echo "   • Malaysia (MY) - Master & PhD"
echo "   • Amerika (US) - Master & PhD"
echo ""
echo -e "${BLUE}⏱️  Estimasi waktu: 30-60 menit${NC}"
echo -e "${BLUE}📈 Target hasil: 500-1500 beasiswa baru${NC}"
echo ""

read -p "Mulai discovery? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Discovery dibatalkan."
    exit 0
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "${GREEN}🚀 Starting Discovery...${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Log file
LOGFILE="/tmp/scholarship_discovery_$(date +%Y%m%d_%H%M%S).log"
echo "📝 Log file: $LOGFILE"
echo ""

# Function to run discovery
run_discovery() {
    local countries=$1
    local region=$2
    
    echo ""
    echo -e "${BLUE}🌏 Discovering $region: $countries${NC}"
    echo ""
    
    python3 -m scholarship_agent discover \
        --countries "$countries" \
        --levels master,phd \
        --max-links 20 \
        2>&1 | tee -a "$LOGFILE"
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ $region selesai${NC}"
    else
        echo -e "${YELLOW}⚠️  $region selesai dengan warnings${NC}"
    fi
    
    # Show updated stats
    echo ""
    echo -e "${BLUE}📊 Total sekarang:${NC}"
    python3 -m scholarship_agent stats | grep "opportunities" | head -1
    echo ""
}

# Asia Tenggara & Asia Timur
run_discovery "ID,SG,MY" "Asia Tenggara"
run_discovery "JP,KR,CN" "Asia Timur"

# Oceania
run_discovery "AU,NZ" "Australia & Selandia Baru"

# Eropa Barat
run_discovery "GB,DE,FR,NL" "Eropa Barat"

# Eropa Utara
run_discovery "SE,NO,DK,FI" "Eropa Utara"

# Amerika
run_discovery "US,CA" "Amerika Utara"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "${GREEN}✅ DISCOVERY SELESAI!${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Final stats
echo -e "${BLUE}📊 Statistik Final:${NC}"
python3 -m scholarship_agent stats
echo ""

echo -e "${BLUE}📂 Coverage per negara:${NC}"
python3 -m scholarship_agent coverage | grep -A 50 "by_country" | head -30
echo ""

echo -e "${YELLOW}📋 Langkah selanjutnya:${NC}"
echo "1. Lihat hasil di website: http://localhost:5555"
echo "2. Search beasiswa: python3 -m scholarship_agent search --country ID"
echo "3. Rank beasiswa: python3 -m scholarship_agent rank --top 20"
echo ""
echo -e "${GREEN}Log file tersimpan di: $LOGFILE${NC}"
echo ""
