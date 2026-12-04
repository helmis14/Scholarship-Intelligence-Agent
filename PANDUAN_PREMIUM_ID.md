# 🎓 Panduan Sistem Premium Scholarship Intelligence Agent

## 📋 Struktur Database

### Database Utama: `private.db`

**Tabel-tabel penting:**

1. **`users`** - Akun pengguna
   ```sql
   - id (TEXT PRIMARY KEY, format: "usr_xxxxxxxxxxxx")
   - email_lookup (TEXT, hash untuk lookup email)
   - email (TEXT, encrypted)
   - pw_hash (TEXT, password hash dengan scrypt)
   - profile_id (TEXT, format: "prf_xxxxxxxxxxxx")
   - created_at (TEXT, ISO timestamp)
   - consent (TEXT, JSON dengan terms acceptance)
   - auth_provider (TEXT, "supabase" kalau login via Supabase)
   - auth_subject (TEXT, Supabase user ID)
   - disabled (INTEGER, 0/1)
   - locked_until (TEXT, lockout timestamp)
   - failed_logins (INTEGER)
   - last_login_at (TEXT)
   ```

2. **`memberships`** - Status keanggotaan (Free/Premium)
   ```sql
   - user_id (TEXT PRIMARY KEY)
   - plan (TEXT, "free" atau "premium")
   - paid_until (TEXT, format: "YYYY-MM-DD")
   - destinations (TEXT, JSON array kode negara, contoh: ["ID","US","AU"])
   - note (TEXT, encrypted, catatan admin tentang pembayaran)
   - updated_at (TEXT)
   - updated_by (TEXT, email admin yang update)
   ```

3. **`plan_settings`** - Pengaturan paket
   ```sql
   - id (INTEGER PRIMARY KEY, selalu = 1)
   - data (TEXT, JSON dengan struktur:)
     {
       "free": {
         "features": ["search"],
         "max_destinations": 1
       },
       "premium": {
         "price": "Rp 150.000/bulan",
         "how_to_pay": "Transfer ke BCA 1234567890"
       }
     }
   ```

4. **`auth_tokens`** - Session tokens
   ```sql
   - token_hash (TEXT PRIMARY KEY, SHA-256 hash)
   - user_id (TEXT)
   - kind (TEXT, "session")
   - created_at (TEXT)
   - expires_at (TEXT, 30 hari dari created_at)
   - last_used_at (TEXT, idle timeout 7 hari)
   ```

5. **`profiles`** - Profil pelamar (encrypted)
   ```sql
   - id (TEXT PRIMARY KEY, format: "prf_xxxxxxxxxxxx")
   - data (TEXT, encrypted JSON)
   - updated_at (TEXT)
   ```

### Database Publik: `catalog.db`

Berisi data beasiswa publik:
- `opportunities` - Daftar beasiswa
- `providers` - Institusi pemberi beasiswa
- `deadlines` - Deadline beasiswa
- `search_jobs` - History pencarian otomatis

---

## 🔑 Cara Menjadi Premium

### **Opsi 1: Via Admin Email (Rekomendasi)**

Jika email Anda terdaftar sebagai admin, Anda otomatis Premium tanpa batasan.

**Langkah:**

1. Set environment variable:
   ```bash
   export SCHOLAR_ADMIN_EMAILS="email@anda.com,admin2@contoh.com"
   ```

2. Atau tambahkan di `.env`:
   ```bash
   SCHOLAR_ADMIN_EMAILS=email@anda.com,admin2@contoh.com
   ```

3. Restart server:
   ```bash
   pkill -f "scholarship_agent serve"
   cd ~/Scholarship-Intelligence-Agent
   SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555
   ```

4. Login dengan email tersebut → Otomatis Premium + akses Admin Panel!

---

### **Opsi 2: Via Database Manual (Developer Mode)**

Untuk testing atau development, ubah langsung di database:

**Langkah:**

1. Stop server:
   ```bash
   pkill -f "scholarship_agent serve"
   ```

2. Buka database:
   ```bash
   cd ~/Scholarship-Intelligence-Agent
   sqlite3 data/private/private.db
   ```

3. Cek user Anda:
   ```sql
   SELECT id, email, profile_id FROM users;
   ```

4. Jadikan Premium (ganti `usr_xxxxx` dengan user_id Anda):
   ```sql
   -- Lihat membership saat ini
   SELECT * FROM memberships WHERE user_id = 'usr_xxxxx';
   
   -- Buat Premium (berlaku 1 tahun)
   INSERT INTO memberships (user_id, plan, paid_until, destinations, note, updated_at, updated_by)
   VALUES (
     'usr_xxxxx',
     'premium',
     '2026-12-31',
     '[]',
     '',
     '2024-11-27T10:00:00+00:00',
     'admin@test.com'
   )
   ON CONFLICT(user_id) DO UPDATE SET
     plan = 'premium',
     paid_until = '2026-12-31',
     updated_at = '2024-11-27T10:00:00+00:00';
   ```

5. Keluar dari sqlite:
   ```sql
   .exit
   ```

6. Restart server dan login kembali.

---

### **Opsi 3: Via Admin Panel (Production Mode)**

Jika sudah ada admin:

1. Login sebagai admin (email di `SCHOLAR_ADMIN_EMAILS`)
2. Buka: http://localhost:5555/#/admin
3. Cari user di tabel Users
4. Klik Edit → Ubah:
   - **Plan:** `premium`
   - **Paid Until:** `2026-12-31` (atau tanggal lain)
   - **Note:** "Pembayaran via BCA Rp 150.000"
5. Klik Save

---

## 🎯 Fitur Premium vs Free

| Fitur | Free | Premium |
|-------|------|---------|
| **Cari beasiswa** | ✅ Hanya 1 negara tujuan | ✅ Semua negara |
| **Simpan beasiswa** | ❌ | ✅ |
| **Lihat detail lengkap** | ✅ (dalam countries list) | ✅ (semua negara) |
| **Cocokkan beasiswa** | ❌ | ✅ |
| **Kelola aplikasi** | ❌ | ✅ |
| **Buat dokumen AI** | ❌ | ✅ |
| **Export data** | ✅ | ✅ |

---

## 🛠️ Troubleshooting

### **1. CSP Error (Content Security Policy)**

Error yang Anda alami:
```
Refused to apply a stylesheet because its hash, its nonce, or 'unsafe-inline' 
does not appear in the style-src directive
```

**Penyebab:** Browser modern mem-block inline styles untuk keamanan.

**Solusi:**

Cek file `scholarship_agent/webui/index.html`:

```bash
cd ~/Scholarship-Intelligence-Agent
grep "Content-Security-Policy" scholarship_agent/webui/index.html
```

Jika ada CSP yang terlalu strict, Anda bisa:

1. **Opsi A:** Ubah CSP header untuk development:
   ```html
   <meta http-equiv="Content-Security-Policy" 
         content="default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self';">
   ```

2. **Opsi B:** Jalankan tanpa CSP strict (development only):
   Set environment variable:
   ```bash
   export SCHOLAR_ENV=development
   ```

---

### **2. Membership Tidak Muncul**

Jika setelah diubah ke Premium masih tampil Free:

```bash
# Cek membership
sqlite3 ~/Scholarship-Intelligence-Agent/data/private/private.db \
  "SELECT * FROM memberships;"

# Cek apakah tabel ada
sqlite3 ~/Scholarship-Intelligence-Agent/data/private/private.db \
  ".tables"
```

Kalau tabel tidak ada, buat manual:

```sql
CREATE TABLE IF NOT EXISTS memberships (
  user_id TEXT PRIMARY KEY,
  plan TEXT NOT NULL DEFAULT 'free',
  paid_until TEXT,
  destinations TEXT NOT NULL DEFAULT '[]',
  note TEXT NOT NULL DEFAULT '',
  updated_at TEXT,
  updated_by TEXT
);

CREATE TABLE IF NOT EXISTS plan_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  data TEXT NOT NULL
);

-- Insert default settings
INSERT OR IGNORE INTO plan_settings (id, data) VALUES (
  1,
  '{"free":{"features":["search"],"max_destinations":1},"premium":{"price":"Rp 150.000/bulan","how_to_pay":"Transfer BCA"}}'
);
```

---

## 📡 API Endpoints Premium

```bash
# Cek status membership Anda
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:5555/api/v1/account

# Response:
{
  "user_id": "usr_xxxxx",
  "profile_id": "prf_xxxxx",
  "email": "email@anda.com",
  "membership": {
    "plan": "premium",
    "paid_until": "2026-12-31",
    "features": ["search", "matches", "applications", "profile"],
    "destinations": [],
    "max_destinations": null,
    "admin": false
  }
}
```

---

## 🚀 Quick Start untuk Testing Premium

**Cara tercepat (tanpa Supabase):**

```bash
# 1. Set admin email
cd ~/Scholarship-Intelligence-Agent
echo 'SCHOLAR_ADMIN_EMAILS=admin@test.com' >> .env

# 2. Build demo catalog
python3 tests/build_demo_catalog.py /tmp/demo-premium heldout_x heldout_w

# 3. Start server
SCHOLAR_DATA_DIR=/tmp/demo-premium python3 -m scholarship_agent serve --port 5555

# 4. Buka browser: http://localhost:5555
# 5. Register dengan email: admin@test.com
# 6. Anda otomatis Premium!
```

---

## 🔐 Supabase Integration (Opsional)

Jika ingin menggunakan Supabase untuk authentication:

1. **Buat project di Supabase.com**

2. **Copy credentials:**
   - Project URL: `https://xxxxx.supabase.co`
   - Anon/Public Key: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`

3. **Set environment variables:**
   ```bash
   export SUPABASE_URL="https://xxxxx.supabase.co"
   export SUPABASE_PUBLISHABLE_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
   ```

4. **Supabase hanya untuk login/signup**
   - Data beasiswa tetap di `catalog.db` (lokal)
   - Data profil tetap di `private.db` (encrypted lokal)
   - Supabase hanya handle: register, login, password reset, email confirmation

5. **Membership tetap di database lokal** (bukan di Supabase!)
   - Tabel `memberships` ada di `private.db`
   - Admin tetap via `SCHOLAR_ADMIN_EMAILS`

---

## 📊 Database Location

```
~/Scholarship-Intelligence-Agent/
├── data/
│   ├── catalog.db          # Public (beasiswa)
│   └── private/
│       └── private.db      # Private (users, profiles, memberships)
└── scholarship_agent/
    ├── store.py            # Database schema
    ├── accounts.py         # User management
    ├── web.py              # API + membership logic
    └── webui/              # Frontend files
        └── index.html
```

---

## ✅ Verifikasi Status Premium

Setelah setting, verifikasi dengan:

```bash
# 1. Cek di database
sqlite3 ~/Scholarship-Intelligence-Agent/data/private/private.db \
  "SELECT u.email, m.plan, m.paid_until 
   FROM users u 
   LEFT JOIN memberships m ON u.id = m.user_id;"

# 2. Via API
curl http://localhost:5555/api/v1/meta/plans

# 3. Login ke website dan lihat di dashboard
# Kalau Premium: akan ada menu "Applications", "Matches", "Profile"
# Kalau Admin: akan ada menu "Admin" di sidebar
```

---

## 🎓 Kesimpulan

**Untuk testing lokal, cara termudah:**

```bash
export SCHOLAR_ADMIN_EMAILS="email@anda.com"
cd ~/Scholarship-Intelligence-Agent
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555
```

Lalu register dengan email tersebut → Otomatis Premium + Admin!

**Untuk production:**
- Gunakan Supabase untuk authentication
- Kelola membership via Admin Panel
- Set harga di plan_settings

**Database ada di lokal, bukan Supabase!**
- Supabase = Login only
- SQLite lokal = Semua data (beasiswa, profil, membership)

---

Semoga membantu! 🚀
