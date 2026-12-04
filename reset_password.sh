#!/bin/bash

##############################################################################
# Script untuk Reset Password User
# Scholarship Intelligence Agent
##############################################################################

echo "════════════════════════════════════════════════════════════════"
echo "    🔐 PASSWORD RESET - Scholarship Agent"
echo "════════════════════════════════════════════════════════════════"
echo ""

cd ~/Scholarship-Intelligence-Agent

# Warna
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}📋 Daftar User:${NC}"
echo ""

sqlite3 data/private/private.db << EOF
.headers on
.mode column
SELECT id, created_at, last_login_at, failed_logins FROM users;
EOF

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Input user ID
read -p "📧 Masukkan User ID yang akan direset: " USER_ID

if [ -z "$USER_ID" ]; then
    echo -e "${RED}❌ User ID tidak boleh kosong!${NC}"
    exit 1
fi

# Check if user exists
USER_EXISTS=$(sqlite3 data/private/private.db "SELECT COUNT(*) FROM users WHERE id='$USER_ID';")

if [ "$USER_EXISTS" -eq 0 ]; then
    echo -e "${RED}❌ User ID tidak ditemukan!${NC}"
    exit 1
fi

echo ""
read -p "🔑 Masukkan password baru (min 10 karakter): " NEW_PASSWORD

if [ ${#NEW_PASSWORD} -lt 10 ]; then
    echo -e "${RED}❌ Password harus minimal 10 karakter!${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}⚙️  Generating password hash...${NC}"

# Generate password hash using Python
NEW_HASH=$(python3 << PYEOF
from scholarship_agent.accounts import hash_password
print(hash_password("$NEW_PASSWORD"))
PYEOF
)

if [ -z "$NEW_HASH" ]; then
    echo -e "${RED}❌ Gagal generate password hash!${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Hash generated successfully${NC}"
echo ""
echo -e "${YELLOW}📝 Updating database...${NC}"

# Update password, reset failed logins, unlock account
sqlite3 data/private/private.db << EOF
UPDATE users 
SET pw_hash = '$NEW_HASH',
    failed_logins = 0,
    locked_until = NULL
WHERE id = '$USER_ID';
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Password berhasil direset!${NC}"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo -e "${GREEN}✅ RESET BERHASIL!${NC}"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    echo -e "${BLUE}📋 Detail:${NC}"
    echo "   User ID: $USER_ID"
    echo "   Password Baru: $NEW_PASSWORD"
    echo ""
    echo -e "${YELLOW}🌐 Login sekarang:${NC}"
    echo "   1. Buka: http://localhost:5555"
    echo "   2. Login dengan password baru"
    echo ""
else
    echo -e "${RED}❌ Gagal update database!${NC}"
    exit 1
fi
