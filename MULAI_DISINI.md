# 🎓 MULAI DISINI - Scholarship Intelligence Agent

> **Website sudah jalan di: http://localhost:5555** ✅  
> Server PID: 66049 | Data: /tmp/demo-scholar | 226 beasiswa demo loaded

---

## 🚀 QUICK START (3 Langkah)

### 1️⃣ **Set Email Admin untuk Premium**

```bash
cd ~/Scholarship-Intelligence-Agent
./set_admin.sh
```

Masukkan email Anda, lalu pilih `y` untuk langsung jalankan server.

### 2️⃣ **Buka Browser**

```
http://localhost:5555
```

### 3️⃣ **Register dengan Email Admin**

Gunakan email yang sama dengan step 1 → Otomatis Premium + Admin Access!

---

## 📊 Struktur Database

### **Lokasi File Database:**

```
~/Scholarship-Intelligence-Agent/
├── data/
│   ├── catalog.db          # 📚 Beasiswa (public)
│   └── private/
│       └── private.db      # 🔐 Users, Profiles, Memberships
```

### **Tabel-tabel Penting:**

#### **A. Database: `private.db` (Private)**

| Tabel | Fungsi | Kolom Penting |
|-------|--------|---------------|
| `users` | Akun pengguna | `id`, `email` (encrypted), `profile_id`, `auth_provider` |
| `memberships` | Status Premium/Free | `user_id`, `plan`, `paid_until`, `destinations` |
| `plan_settings` | Setting paket | `data` (JSON: free features, premium price) |
| `profiles` | Data pelamar | `id`, `data` (encrypted: nama, GPA, dll) |
| `applications` | Aplikasi beasiswa | `id`, `opportunity_id`, `profile_id`, `status` |
| `documents` | Draft dokumen | `id`, `application_id`, `kind`, `content` |
| `auth_tokens` | Session tokens | `token_hash`, `user_id`, `expires_at` |

#### **B. Database: `catalog.db` (Public)**

| Tabel | Fungsi | Kolom Penting |
|-------|--------|---------------|
| `opportunities` | Daftar beasiswa | `id`, `title`, `provider_id`, `level`, `funding` |
| `providers` | Institusi | `id`, `name`, `country`, `type` |
| `deadlines` | Deadline beasiswa | `opportunity_id`, `date`, `cycle` |
| `pages` | Halaman web scraped | `url`, `fetched_at`, `content` |

---

## 🔑 Cara Menjadi Premium

### **Metode 1: Admin Email (Termudah)** ⭐

```bash
# 1. Set admin
export SCHOLAR_ADMIN_EMAILS="email@anda.com"

# 2. Atau via script
cd ~/Scholarship-Intelligence-Agent
./set_admin.sh

# 3. Register dengan email tersebut → Otomatis Premium!
```

**Keuntungan:**
- ✅ Otomatis Premium selamanya
- ✅ Akses Admin Panel
- ✅ Bisa upgrade user lain ke Premium
- ✅ Tidak butuh database manual

---

### **Metode 2: Edit Database Manual**

```bash
# 1. Stop server
pkill -f "scholarship_agent serve"

# 2. Buka database
cd ~/Scholarship-Intelligence-Agent
sqlite3 data/private/private.db

# 3. Lihat user Anda
SELECT id, email, profile_id FROM users;
# Output: usr_abc123def456 | email@encrypted | prf_xyz789

# 4. Jadikan Premium (ganti user_id!)
INSERT INTO memberships (user_id, plan, paid_until, destinations, note, updated_at, updated_by)
VALUES (
  'usr_abc123def456',               -- Ganti dengan ID Anda!
  'premium',
  '2026-12-31',
  '[]',
  '',
  datetime('now'),
  'admin'
)
ON CONFLICT(user_id) DO UPDATE SET
  plan = 'premium',
  paid_until = '2026-12-31',
  updated_at = datetime('now');

# 5. Keluar
.exit

# 6. Restart server
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555
```

---

### **Metode 3: Via Admin Panel** (Production)

Jika sudah ada admin:

1. Login sebagai admin
2. Buka: `http://localhost:5555/#/admin`
3. Cari user di tabel Users
4. Klik Edit, ubah:
   - **Plan:** `premium`
   - **Paid Until:** `2026-12-31`
   - **Destinations:** `[]` (kosong = semua negara)
   - **Note:** "Pembayaran via BCA"
5. Save

---

## 🎯 Perbedaan Free vs Premium

| Fitur | Free | Premium |
|-------|------|---------|
| **Cari beasiswa** | ✅ 1 negara saja | ✅ Semua negara (200+) |
| **Lihat detail** | ✅ | ✅ |
| **Cocokkan beasiswa** | ❌ | ✅ |
| **Simpan beasiswa** | ❌ | ✅ |
| **Kelola aplikasi** | ❌ | ✅ |
| **Buat dokumen AI** | ❌ | ✅ |
| **Export data** | ✅ | ✅ |
| **Max negara** | 1 (pilih 1x) | Unlimited |

---

## 🛠️ Fix Error CSP (Content Security Policy)

Error yang muncul:
```
Refused to apply a stylesheet because its hash, its nonce, or 'unsafe-inline' 
does not appear in the style-src directive
```

### **Penyebab:**
CSP terlalu strict, block inline styles di `app.css` atau `app.js`.

### **Solusi 1: Development Mode** ⭐

```bash
export SCHOLAR_ENV=development
cd ~/Scholarship-Intelligence-Agent
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555
```

Ini akan relax CSP untuk development.

### **Solusi 2: Edit CSP Header (Advanced)**

Edit file `scholarship_agent/web.py`:

Cari baris:
```python
UI_CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; ...")
```

Ubah jadi:
```python
UI_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; ...")
```

**⚠️ Warning:** Hanya untuk testing! Production harus strict.

---

## 🔐 Supabase Integration (Opsional)

**Supabase = Login cloud, data tetap lokal!**

### **Setup:**

1. Buat project di https://supabase.com

2. Copy credentials dari Settings → API:
   ```
   Project URL: https://xxxxx.supabase.co
   anon/public key: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```

3. Set environment:
   ```bash
   export SUPABASE_URL="https://xxxxx.supabase.co"
   export SUPABASE_PUBLISHABLE_KEY="eyJhbGciOi..."
   ```

4. Restart server

### **Yang Perlu Dipahami:**

| Disimpan di Supabase | Disimpan Lokal (SQLite) |
|----------------------|-------------------------|
| Email (login) | Profil lengkap (encrypted) |
| Password hash | Beasiswa saved |
| Confirmation email | Aplikasi & dokumen |
| Session token | **Membership (Premium/Free)** |
| | Search history |

**Kesimpulan:** Supabase hanya untuk authentication. Data utama tetap di lokal!

---

## 🚀 Command Cheat Sheet

### **Start Server:**

```bash
# Default (port 5555)
cd ~/Scholarship-Intelligence-Agent
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555

# Dengan admin
SCHOLAR_ADMIN_EMAILS="email@anda.com" \
SCHOLAR_DATA_DIR=/tmp/demo-scholar \
python3 -m scholarship_agent serve --port 5555

# Production (dengan Supabase)
SCHOLAR_ENV=production \
SUPABASE_URL="https://xxxxx.supabase.co" \
SUPABASE_PUBLISHABLE_KEY="eyJhbGci..." \
python3 -m scholarship_agent serve --port 8765
```

### **Stop Server:**

```bash
pkill -f "scholarship_agent serve"
# atau kill PID tertentu
kill 66049
```

### **Build Demo Catalog:**

```bash
cd ~/Scholarship-Intelligence-Agent
python3 tests/build_demo_catalog.py /tmp/demo-scholar heldout_x heldout_w
```

### **Cek Database:**

```bash
# Private (users, memberships)
sqlite3 ~/Scholarship-Intelligence-Agent/data/private/private.db

# Public (beasiswa)
sqlite3 ~/Scholarship-Intelligence-Agent/data/catalog.db

# Contoh query
SELECT u.email, m.plan, m.paid_until 
FROM users u 
LEFT JOIN memberships m ON u.id = m.user_id;
```

### **Discovery Beasiswa Baru:**

```bash
# Indonesia, Master, 3 universitas
python3 -m scholarship_agent discover-official \
  --countries ID \
  --level master \
  --max-unis 3

# Batch discovery 46 negara
python3 -m scholarship_agent batch-discovery \
  --countries ID,MY,SG,AU,US,UK,JP \
  --output-log /tmp/discovery.log
```

---

## 📡 API Testing

### **Health Check:**

```bash
curl http://localhost:5555/api/v1/health
# {"ok":true,"schema_version":"1.0","encryption_at_rest":true}
```

### **Search (Public):**

```bash
curl "http://localhost:5555/api/v1/opportunities?q=master&country=ID&level=master&limit=10"
```

### **Register:**

```bash
curl -X POST http://localhost:5555/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Password123!",
    "accept_terms": true,
    "accept_privacy": true,
    "age_confirmed": true
  }'
# Returns: {"token":"...", "user":{"user_id":"usr_...","email":"...","profile_id":"prf_..."}}
```

### **Login:**

```bash
curl -X POST http://localhost:5555/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Password123!"
  }'
```

### **Account Info (dengan token):**

```bash
TOKEN="your_token_here"
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5555/api/v1/account
```

---

## 🎓 Tutorial: First Time Setup

### **Scenario: Local Testing dengan Admin Access**

```bash
# Step 1: Set admin email
cd ~/Scholarship-Intelligence-Agent
export SCHOLAR_ADMIN_EMAILS="admin@test.com"

# Step 2: Build demo data (226 beasiswa)
python3 tests/build_demo_catalog.py /tmp/demo-scholar heldout_x heldout_w

# Step 3: Start server
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent serve --port 5555

# Step 4: Buka browser
open http://localhost:5555

# Step 5: Register dengan email: admin@test.com
# Password: Password123! (min 10 karakter)

# Step 6: Cek premium status
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:5555/api/v1/account
# Output: "plan": "premium", "admin": true ✅
```

---

## 🐛 Troubleshooting

### **1. Website tidak muncul / blank page**

**Cek:**
```bash
# Server running?
lsof -i :5555

# Logs?
tail -f /tmp/scholar_web.log

# Health check?
curl http://localhost:5555/api/v1/health
```

**Fix:**
- Clear browser cache (Cmd+Shift+R)
- Coba browser lain
- Cek console browser (F12 → Console)

---

### **2. CSP Error di console**

**Fix:**
```bash
export SCHOLAR_ENV=development
# Restart server
```

---

### **3. Membership tidak muncul**

**Cek:**
```bash
sqlite3 ~/Scholarship-Intelligence-Agent/data/private/private.db \
  "SELECT * FROM memberships;"
```

**Fix:**
Buat tabel manual (lihat Metode 2 di atas).

---

### **4. Port sudah dipakai**

```bash
# Cek port 5555
lsof -i :5555

# Gunakan port lain
python3 -m scholarship_agent serve --port 6000
```

---

### **5. Database locked**

```bash
# Tutup semua koneksi
pkill -f "scholarship_agent"
pkill -f "sqlite3"

# Restart
```

---

## 📚 Dokumentasi Lengkap

| File | Deskripsi |
|------|-----------|
| `PANDUAN_PREMIUM_ID.md` | Penjelasan detail database & premium |
| `PANDUAN_CEPAT_ID.md` | Quick start discovery beasiswa |
| `START_HERE.md` | Official domain discovery guide |
| `docs/scholarship-agent/API.md` | API reference lengkap |
| `scholarship_agent/webui/README-site.md` | Private site notes |

---

## ✅ Verification Checklist

Setelah setup, cek:

- [ ] Server running di http://localhost:5555
- [ ] Health endpoint OK: `curl http://localhost:5555/api/v1/health`
- [ ] Bisa register user baru
- [ ] Admin email dapat status Premium
- [ ] Dashboard muncul dengan benar
- [ ] Search beasiswa jalan
- [ ] Tidak ada error CSP di console (atau gunakan dev mode)

---

## 🎯 Next Steps

1. **Testing Lokal:** Gunakan demo catalog (`/tmp/demo-scholar`, 226 beasiswa)
2. **Discovery Real:** Jalankan `discover-official` untuk scrape beasiswa baru
3. **Production:** Setup Supabase + hosting + backup
4. **Customize:** Edit `plan_settings` untuk harga Premium
5. **Admin Panel:** Kelola users di http://localhost:5555/#/admin

---

## 📞 Support

Jika ada masalah:

1. Cek logs: `tail -f /tmp/scholar_web.log`
2. Test API: `curl http://localhost:5555/api/v1/health`
3. Cek database: `sqlite3 data/private/private.db ".tables"`
4. Browser console (F12) untuk error frontend

---

**Server Status:**  
✅ Running on http://localhost:5555  
📊 Data: /tmp/demo-scholar  
🎓 Beasiswa: 226 (demo)  
🔑 PID: 66049  

**Quick Commands:**
```bash
# Check server
curl http://localhost:5555/api/v1/health

# Stop server
kill 66049

# Restart with admin
SCHOLAR_ADMIN_EMAILS="admin@test.com" \
SCHOLAR_DATA_DIR=/tmp/demo-scholar \
python3 -m scholarship_agent serve --port 5555
```

---

Selamat menggunakan! 🚀🎓
