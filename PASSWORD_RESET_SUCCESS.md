# ✅ PASSWORD BERHASIL DIRESET!

## 🎉 STATUS: SUKSES!

Password Anda sudah berhasil direset!

---

## 🔐 LOGIN CREDENTIALS:

```
Email: sulaemanfc48@gmail.com
Password: Password123!
```

**User ID:** `usr_7ca08bc0c9eb1c057d15`  
**Created:** 2026-10-28  
**Status:** ✅ Active, Unlocked, 0 failed attempts

---

## 🌐 CARA LOGIN:

### **1. Buka Website:**
```
http://localhost:5555
```

Atau di terminal:
```bash
open http://localhost:5555
```

### **2. Login dengan Credentials:**
- **Email:** `sulaemanfc48@gmail.com`
- **Password:** `Password123!`

### **3. Klik "Log in"**

✅ Anda sudah bisa akses 7,169 beasiswa!

---

## 🔄 CARA GANTI PASSWORD (Setelah Login):

### **Via Website:**
1. Login → Settings (⚙️)
2. Klik "Change Password"
3. Old Password: `Password123!`
4. New Password: `PasswordBaru123!`
5. Save

### **Via Database (Jika Lupa Lagi):**

```bash
cd ~/Scholarship-Intelligence-Agent

# Generate hash untuk password baru
python3 << 'PYEOF'
from scholarship_agent.accounts import hash_password
new_hash = hash_password("PasswordBaru123!")
print(new_hash)
PYEOF

# Copy hash yang muncul, lalu:
sqlite3 data/private/private.db

# Update password
UPDATE users 
SET pw_hash = '<paste hash disini>',
    failed_logins = 0,
    locked_until = NULL
WHERE id = 'usr_7ca08bc0c9eb1c057d15';

.exit
```

---

## 🛠️ TROUBLESHOOTING:

### **1. Masih "Wrong Password"?**

**Cek apakah server sudah restart:**
```bash
# Stop server
pkill -f "scholarship_agent serve"

# Start ulang
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent serve --port 5555

# Buka browser baru (atau clear cache)
open http://localhost:5555
```

---

### **2. Akun Terkunci (Locked)?**

**Reset lockout:**
```bash
cd ~/Scholarship-Intelligence-Agent
sqlite3 data/private/private.db << EOF
UPDATE users 
SET failed_logins = 0,
    locked_until = NULL
WHERE id = 'usr_7ca08bc0c9eb1c057d15';
EOF
```

---

### **3. Lupa Email?**

**Lihat semua users:**
```bash
cd ~/Scholarship-Intelligence-Agent
python3 << 'PYEOF'
from scholarship_agent.store import Store

store = Store()
rows = store.q("SELECT id, email, created_at FROM users")
for row in rows:
    user = dict(row)
    email = store.dec(user['email'], 'users', 'email')
    print(f"ID: {user['id']}")
    print(f"Email: {email}")
    print(f"Created: {user['created_at']}")
    print("---")
PYEOF
```

---

### **4. Buat User Baru?**

**Via Website:**
1. Buka http://localhost:5555
2. Klik "Register"
3. Email baru + password
4. Done!

**Via API:**
```bash
curl -X POST http://localhost:5555/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "emailbaru@test.com",
    "password": "Password123!",
    "accept_terms": true,
    "accept_privacy": true,
    "age_confirmed": true
  }'
```

---

## 💎 UPGRADE KE PREMIUM:

### **Set Admin Email:**

```bash
# 1. Stop server
pkill -f "scholarship_agent serve"

# 2. Set admin
export SCHOLAR_ADMIN_EMAILS="sulaemanfc48@gmail.com"

# 3. Restart server
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent serve --port 5555

# 4. Login → Otomatis Premium! ✅
```

### **Atau Update di Database:**

```bash
cd ~/Scholarship-Intelligence-Agent
sqlite3 data/private/private.db << EOF
-- Buat tabel memberships jika belum ada
CREATE TABLE IF NOT EXISTS memberships (
  user_id TEXT PRIMARY KEY,
  plan TEXT NOT NULL DEFAULT 'free',
  paid_until TEXT,
  destinations TEXT NOT NULL DEFAULT '[]',
  note TEXT NOT NULL DEFAULT '',
  updated_at TEXT,
  updated_by TEXT
);

-- Set Premium
INSERT INTO memberships (user_id, plan, paid_until, destinations, updated_at)
VALUES ('usr_7ca08bc0c9eb1c057d15', 'premium', '2026-12-31', '[]', datetime('now'))
ON CONFLICT(user_id) DO UPDATE SET 
  plan='premium', 
  paid_until='2026-12-31',
  updated_at=datetime('now');

-- Verify
SELECT user_id, plan, paid_until FROM memberships;
EOF
```

---

## 📊 QUICK DATABASE QUERIES:

### **Lihat Info User:**
```bash
cd ~/Scholarship-Intelligence-Agent
sqlite3 data/private/private.db << EOF
.headers on
.mode column
SELECT id, created_at, last_login_at, failed_logins, disabled 
FROM users 
WHERE id = 'usr_7ca08bc0c9eb1c057d15';
EOF
```

### **Lihat Membership Status:**
```bash
sqlite3 data/private/private.db << EOF
.headers on
.mode column
SELECT u.id, m.plan, m.paid_until, m.destinations
FROM users u
LEFT JOIN memberships m ON u.id = m.user_id
WHERE u.id = 'usr_7ca08bc0c9eb1c057d15';
EOF
```

### **Lihat Sessions (Tokens):**
```bash
sqlite3 data/private/private.db << EOF
.headers on
.mode column
SELECT user_id, kind, created_at, expires_at, last_used_at
FROM auth_tokens
WHERE user_id = 'usr_7ca08bc0c9eb1c057d15';
EOF
```

---

## 🔒 SECURITY TIPS:

### **1. Gunakan Password Kuat:**
- Min 10 karakter
- Kombinasi huruf besar, kecil, angka, simbol
- Jangan gunakan email sebagai password
- Contoh kuat: `MyStr0ng!P@ssw0rd2024`

### **2. Database Private:**
Database sudah encrypted (AES-256-GCM):
```bash
ls -la ~/Scholarship-Intelligence-Agent/data/private/
# Permissions: -rw------- (600) = only you can read/write
```

### **3. Backup Database:**
```bash
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent backup

# List backups
python3 -m scholarship_agent backups
```

---

## 🚀 QUICK START AFTER LOGIN:

### **1. Search Beasiswa:**
```
http://localhost:5555/#/search
```

Keyword: `"master"`, `"computer science"`, `"fully funded"`

### **2. Filter:**
- **Negara:** Indonesia, Jepang, Korea, Australia
- **Level:** Master, PhD
- **Funding:** Full, Partial
- **Status:** Open now

### **3. Save Favorit (Premium):**
Klik ⭐ di setiap beasiswa → Track di Applications

### **4. Match dengan Profil (Premium):**
Settings → Profile → Isi data → Cocokkan

---

## ✅ VERIFICATION:

```bash
# Test login via API
curl -X POST http://localhost:5555/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "sulaemanfc48@gmail.com",
    "password": "Password123!"
  }'

# Should return:
# {
#   "token": "...",
#   "user": {
#     "user_id": "usr_7ca08bc0c9eb1c057d15",
#     "email": "sulaemanfc48@gmail.com",
#     "profile_id": "prf_..."
#   }
# }
```

---

## 📚 HELPER SCRIPTS:

| Script | Fungsi | Command |
|--------|--------|---------|
| `reset_password.sh` | Reset password interaktif | `./reset_password.sh` |
| `set_admin.sh` | Set admin email | `./set_admin.sh` |
| `start_server.sh` | Start server otomatis | `./start_server.sh` |

---

## 📞 NEXT STEPS:

1. ✅ Login dengan credentials baru
2. 🔍 Search 7,169 beasiswa
3. 📋 Isi profil (Settings → Profile)
4. 💎 Upgrade ke Premium (opsional)
5. ⭐ Save & track beasiswa favorit

---

## 🎉 SELAMAT!

**Password berhasil direset!**

**Login sekarang:**
```
http://localhost:5555
Email: sulaemanfc48@gmail.com
Password: Password123!
```

**Explore 7,169 beasiswa! 🚀🎓**

---

**Questions?**
```bash
cd ~/Scholarship-Intelligence-Agent
cat PASSWORD_RESET_SUCCESS.md  # Guide ini
cat MULAI_DISINI.md           # Panduan lengkap
```
