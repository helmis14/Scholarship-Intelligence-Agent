#!/bin/bash

##############################################################################
# Script untuk Setting Admin dan Testing Premium
# Scholarship Intelligence Agent
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🔧 SETUP ADMIN & PREMIUM - Scholarship Agent"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Warna
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Fungsi untuk input
read -p "📧 Masukkan email admin Anda: " ADMIN_EMAIL

if [ -z "$ADMIN_EMAIL" ]; then
    echo -e "${RED}❌ Email tidak boleh kosong!${NC}"
    exit 1
fi

echo ""
echo -e "${BLUE}📝 Setting admin email: $ADMIN_EMAIL${NC}"
echo ""

# Update atau buat .env
ENV_FILE=".env"

if [ -f "$ENV_FILE" ]; then
    # Cek apakah SCHOLAR_ADMIN_EMAILS sudah ada
    if grep -q "SCHOLAR_ADMIN_EMAILS=" "$ENV_FILE"; then
        # Update existing
        sed -i.bak "s/SCHOLAR_ADMIN_EMAILS=.*/SCHOLAR_ADMIN_EMAILS=$ADMIN_EMAIL/" "$ENV_FILE"
        echo -e "${GREEN}✅ Updated $ENV_FILE${NC}"
    else
        # Tambahkan baris baru
        echo "" >> "$ENV_FILE"
        echo "# Admin Email for Premium Access" >> "$ENV_FILE"
        echo "SCHOLAR_ADMIN_EMAILS=$ADMIN_EMAIL" >> "$ENV_FILE"
        echo -e "${GREEN}✅ Added to $ENV_FILE${NC}"
    fi
else
    # Buat file baru
    cat > "$ENV_FILE" << EOF
# Scholarship Intelligence Agent Configuration
# Admin Email for Premium Access
SCHOLAR_ADMIN_EMAILS=$ADMIN_EMAIL

# Data Directory (opsional, default: ./data)
# SCHOLAR_DATA_DIR=/path/to/data

# Supabase (opsional, untuk cloud authentication)
# SUPABASE_URL=
# SUPABASE_PUBLISHABLE_KEY=
EOF
    echo -e "${GREEN}✅ Created $ENV_FILE${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "${GREEN}✅ SETUP SELESAI!${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo -e "${YELLOW}📋 LANGKAH SELANJUTNYA:${NC}"
echo ""
echo "1️⃣  Jalankan server:"
echo -e "   ${BLUE}cd ~/Scholarship-Intelligence-Agent${NC}"
echo -e "   ${BLUE}SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555${NC}"
echo ""
echo "2️⃣  Buka browser: ${GREEN}http://localhost:5555${NC}"
echo ""
echo "3️⃣  Register dengan email: ${GREEN}$ADMIN_EMAIL${NC}"
echo ""
echo "4️⃣  Anda akan otomatis mendapat akses:"
echo "    ✅ Premium (unlimited)"
echo "    ✅ Admin Panel (/admin)"
echo "    ✅ Semua fitur"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Export untuk session saat ini
export SCHOLAR_ADMIN_EMAILS="$ADMIN_EMAIL"
echo -e "${BLUE}💡 Tip: Environment variable sudah di-export untuk session ini${NC}"
echo -e "   Untuk permanent, restart terminal atau run: ${GREEN}source $ENV_FILE${NC}"
echo ""

# Tanya apakah mau langsung jalankan server
read -p "🚀 Jalankan server sekarang? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo -e "${BLUE}🔄 Starting server...${NC}"
    echo ""
    
    # Stop existing server jika ada
    pkill -f "scholarship_agent serve" 2>/dev/null
    sleep 2
    
    # Build demo catalog jika belum ada
    if [ ! -d "/tmp/demo-scholar" ]; then
        echo -e "${YELLOW}📦 Building demo catalog...${NC}"
        python3 tests/build_demo_catalog.py /tmp/demo-scholar heldout_x heldout_w
    fi
    
    # Start server
    echo -e "${GREEN}🌐 Server starting on http://localhost:5555${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
    echo ""
    SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555
fi
