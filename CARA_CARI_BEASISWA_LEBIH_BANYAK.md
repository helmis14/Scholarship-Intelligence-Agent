# 🔍 Cara Cari Beasiswa Lebih Banyak - Scholarship Intelligence Agent

> **Saat ini: 7,158 beasiswa di database utama | 226 di demo**  
> **Target: 1,000-5,000 beasiswa dari sumber resmi**

---

## 📊 Status Database Saat Ini

### **Database Utama (~/Scholarship-Intelligence-Agent/data/):**
```bash
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent stats
```

**Output:**
```json
{
  "opportunities": 7158,
  "verified": 324,
  "extracted_unverified": 5906,
  "conflicting": 633
}
```

### **Demo Database (/tmp/demo-scholar/):**
```bash
SCHOLAR_DATA_DIR=/tmp/demo-scholar python3 -m scholarship_agent stats
```

**Output:**
```json
{
  "opportunities": 226,
  "verified": 0
}
```

---

## 🚀 Metode 1: Discovery Otomatis (Recommended)

### **A. Script All-in-One (Termudah)**

```bash
cd ~/Scholarship-Intelligence-Agent
./discover_more.sh
```

**Ini akan:**
- ✅ Cari beasiswa dari 15+ negara prioritas
- ✅ Level: Master & PhD
- ✅ Estimasi: 500-1,500 beasiswa baru
- ✅ Waktu: 30-60 menit
- ✅ Auto log ke /tmp/scholarship_discovery_*.log

**Negara yang dicari:**
- 🇮🇩 Indonesia, 🇸🇬 Singapura, 🇲🇾 Malaysia
- 🇯🇵 Jepang, 🇰🇷 Korea, 🇨🇳 China
- 🇦🇺 Australia, 🇳🇿 Selandia Baru
- 🇬🇧 Inggris, 🇩🇪 Jerman, 🇫🇷 Perancis, 🇳🇱 Belanda
- 🇸🇪 Swedia, 🇳🇴 Norwegia, 🇩🇰 Denmark, 🇫🇮 Finlandia
- 🇺🇸 Amerika, 🇨🇦 Kanada

---

### **B. Discovery per Negara (Lebih Kontrol)**

#### **1. Indonesia (Prioritas Tinggi)**

```bash
cd ~/Scholarship-Intelligence-Agent

# Semua level
python3 -m scholarship_agent discover \
  --countries ID \
  --levels bachelor,master,phd \
  --max-links 25 \
  --nationality ID

# Output: 50-150 beasiswa dari LPDP, Kemendikbud, universitas, dll
```

#### **2. Jepang (MEXT, JASSO, Universitas)**

```bash
python3 -m scholarship_agent discover \
  --countries JP \
  --levels master,phd \
  --max-links 30

# Output: 80-200 beasiswa dari MEXT, JASSO, UTokyo, Kyoto-U, dll
```

#### **3. Korea (GKS, Universitas)**

```bash
python3 -m scholarship_agent discover \
  --countries KR \
  --levels master,phd \
  --max-links 25

# Output: 60-150 beasiswa dari GKS, KAIST, Seoul National, dll
```

#### **4. Australia (Australia Awards, Universitas)**

```bash
python3 -m scholarship_agent discover \
  --countries AU \
  --levels master,phd \
  --max-links 30

# Output: 100-250 beasiswa dari Australia Awards, ANU, Melbourne, dll
```

#### **5. Jerman (DAAD, Universitas)**

```bash
python3 -m scholarship_agent discover \
  --countries DE \
  --levels master,phd \
  --max-links 30

# Output: 150-400 beasiswa dari DAAD, TUM, LMU, dll
```

#### **6. Inggris (Chevening, Commonwealth, Universitas)**

```bash
python3 -m scholarship_agent discover \
  --countries GB \
  --levels master,phd \
  --max-links 30

# Output: 120-300 beasiswa dari Chevening, Commonwealth, Oxford, Cambridge, dll
```

---

### **C. Discovery Multi-Negara (Regional)**

#### **Asia Tenggara**

```bash
python3 -m scholarship_agent discover \
  --countries ID,MY,SG,TH,VN,PH \
  --levels master,phd \
  --max-links 20

# Output: 200-500 beasiswa
```

#### **Asia Timur**

```bash
python3 -m scholarship_agent discover \
  --countries JP,KR,CN,TW,HK \
  --levels master,phd \
  --max-links 25

# Output: 300-800 beasiswa
```

#### **Eropa**

```bash
python3 -m scholarship_agent discover \
  --countries GB,DE,FR,NL,SE,NO,DK,FI,CH,AT,IT,ES \
  --levels master,phd \
  --max-links 30

# Output: 800-2000 beasiswa
```

#### **Amerika**

```bash
python3 -m scholarship_agent discover \
  --countries US,CA,BR,MX \
  --levels master,phd \
  --max-links 25

# Output: 400-1000 beasiswa
```

---

## 🎯 Metode 2: Discovery dari Sumber Spesifik

### **A. Hanya Registry Sources (Tanpa Search)**

```bash
# Lebih cepat, hanya dari sumber yang sudah terdaftar
python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU \
  --levels master,phd \
  --no-search \
  --max-links 50

# Output: 200-600 beasiswa, lebih cepat (10-20 menit)
```

### **B. Discovery dengan Sitemap**

```bash
# Gunakan sitemap.xml dari website (lebih cepat & lengkap)
python3 -m scholarship_agent discover \
  --countries ID,JP,KR \
  --levels master,phd \
  --max-links 30
  # sitemap enabled by default

# Output: Lebih banyak halaman ditemukan
```

### **C. Resume Discovery yang Terinterupsi**

```bash
# Jika discovery berhenti di tengah jalan
python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,GB,DE \
  --levels master,phd \
  --resume <JOB_ID>

# Job ID bisa dilihat dari output discovery sebelumnya
```

---

## 🔄 Metode 3: Background Discovery (Recommended untuk Banyak Negara)

### **A. Run di Background dengan Nohup**

```bash
cd ~/Scholarship-Intelligence-Agent

# Start discovery di background
nohup python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,GB,DE,FR,NL,SE,NO,DK,FI,US,CA \
  --levels master,phd \
  --max-links 30 \
  > ~/discovery_$(date +%Y%m%d_%H%M%S).log 2>&1 &

# Simpan PID
echo $! > ~/discovery.pid

# Monitor progress
tail -f ~/discovery_*.log

# Check apakah masih jalan
ps aux | grep $(cat ~/discovery.pid)
```

### **B. Stop Discovery**

```bash
# Stop dengan PID
kill $(cat ~/discovery.pid)

# Atau stop semua discovery
pkill -f "scholarship_agent discover"
```

### **C. Monitor Real-time**

```bash
# Terminal 1: Run discovery
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,GB,DE \
  --levels master,phd \
  --max-links 30 &

# Terminal 2: Monitor stats
watch -n 30 'cd ~/Scholarship-Intelligence-Agent && python3 -m scholarship_agent stats | grep -E "opportunities|verified"'
```

---

## 📊 Lihat Hasil Discovery

### **1. Statistik Keseluruhan**

```bash
python3 -m scholarship_agent stats
```

**Output:**
```json
{
  "opportunities": 7158,
  "verified": 324,
  "by_country": {
    "ID": 143,
    "JP": 267,
    "KR": 152,
    "AU": 198,
    "GB": 456,
    "DE": 712
  }
}
```

### **2. Coverage per Negara**

```bash
python3 -m scholarship_agent coverage | jq '.by_country'
```

### **3. Search Beasiswa Hasil Discovery**

```bash
# Semua beasiswa Indonesia
python3 -m scholarship_agent search --country ID | jq '.opportunities[] | {id, title, provider_name, funding_type}'

# Beasiswa fully funded untuk Master di Jepang
python3 -m scholarship_agent search \
  --country JP \
  --level master \
  --text "fully funded"
```

### **4. Rank Beasiswa Terbaik**

```bash
# Top 20 beasiswa cocok untuk profile Anda
python3 -m scholarship_agent rank --top 20

# Save ke file
python3 -m scholarship_agent rank --top 50 > top_scholarships.json
```

---

## 🎓 Metode 4: Discovery dari Adapter Spesifik

### **A. DAAD (Germany)**

```bash
python3 -m scholarship_agent adapter daad
# Output: 200-500 beasiswa DAAD langsung dari database mereka
```

### **B. Erasmus Mundus (Europe)**

```bash
python3 -m scholarship_agent adapter erasmus_mundus
# Output: 50-150 Erasmus Mundus Joint Masters
```

### **C. EURAXESS (Europe)**

```bash
python3 -m scholarship_agent adapter euraxess
# Output: 100-300 beasiswa PhD & Postdoc di Eropa
```

### **D. Campus France**

```bash
python3 -m scholarship_agent adapter campusfrance --details
# Output: Beasiswa Perancis dari Campus France
```

---

## 🔍 Metode 5: Scrape URL Spesifik

### **Scrape Halaman Beasiswa Manual**

```bash
# Scrape satu URL beasiswa
python3 -m scholarship_agent scrape "https://www.lpdp.kemenkeu.go.id/beasiswa/"

# Scrape beberapa URL
python3 -m scholarship_agent scrape "https://www.scholarships.gov.au/"
python3 -m scholarship_agent scrape "https://www.jasso.go.jp/en/study_j/scholarships/"
```

---

## 📈 Strategi Discovery Efektif

### **Plan 1: Quick Start (30 menit)**

```bash
# Fokus 5 negara prioritas
python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,SG \
  --levels master \
  --max-links 15 \
  --no-sitemaps

# Output: 200-400 beasiswa
```

### **Plan 2: Medium Coverage (2-3 jam)**

```bash
# 10 negara Asia-Pasifik + Eropa
python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,SG,MY,GB,DE,FR,NL \
  --levels master,phd \
  --max-links 25

# Output: 800-1500 beasiswa
```

### **Plan 3: Full Coverage (4-8 jam)**

```bash
# Semua negara prioritas (20+)
nohup python3 -m scholarship_agent discover \
  --countries ID,JP,KR,CN,TW,HK,SG,MY,TH,VN,PH,AU,NZ,GB,DE,FR,NL,SE,NO,DK,FI,CH,AT,IT,ES,US,CA \
  --levels bachelor,master,phd,postdoc \
  --max-links 30 \
  > ~/discovery_full.log 2>&1 &

# Output: 3000-8000 beasiswa
```

---

## 🛠️ Troubleshooting

### **1. Discovery Lambat?**

**Solusi:**
```bash
# Kurangi max-links
python3 -m scholarship_agent discover \
  --countries ID,JP,KR \
  --max-links 10 \
  --no-sitemaps
```

### **2. Rate Limited / Blocked?**

**Solusi:**
```bash
# System otomatis retry dengan backoff
# Atau tambah delay manual
export SCHOLAR_MIN_INTERVAL=5.0  # 5 detik per request

# Resume setelah beberapa saat
python3 -m scholarship_agent discover \
  --countries <remaining> \
  --resume <JOB_ID>
```

### **3. Network Error?**

**Solusi:**
```bash
# Check internet connection
ping google.com

# Resume discovery
python3 -m scholarship_agent discover --resume <JOB_ID>
```

### **4. Tidak Ada Hasil?**

**Cek:**
```bash
# Verifikasi sources
python3 -m scholarship_agent sources --check

# Cek search health
python3 -m scholarship_agent search-health

# Lihat coverage
python3 -m scholarship_agent coverage
```

---

## 📂 Export Hasil

### **Export ke JSON**

```bash
# Semua beasiswa
python3 -m scholarship_agent search > scholarships.json

# Filter negara
python3 -m scholarship_agent search --country ID > scholarships_indonesia.json

# Filter level
python3 -m scholarship_agent search --level master > master_scholarships.json
```

### **Export ke CSV**

```bash
# Gunakan jq untuk convert JSON ke CSV
python3 -m scholarship_agent search --country JP | \
  jq -r '.opportunities[] | [.id, .title, .provider_name, .funding_type, .deadline] | @csv' \
  > japan_scholarships.csv
```

### **Export Top Ranked**

```bash
# Top 50 beasiswa ranked
python3 -m scholarship_agent rank --top 50 > top_50_scholarships.json
```

---

## 🔄 Update & Maintenance

### **Refresh Beasiswa yang Sudah Ada**

```bash
# Update verification status
python3 -m scholarship_agent refresh

# Check kembali semua records
python3 -m scholarship_agent check
```

### **Backup Database**

```bash
# Backup sebelum discovery besar
python3 -m scholarship_agent backup

# Lihat list backup
python3 -m scholarship_agent backups

# Restore jika perlu
python3 -m scholarship_agent restore <backup_id>
```

---

## 📊 Dashboard Monitoring

### **Simple Dashboard**

```bash
#!/bin/bash
while true; do
  clear
  echo "═══════════════════════════════════════════════"
  echo "   📊 SCHOLARSHIP DISCOVERY DASHBOARD"
  echo "═══════════════════════════════════════════════"
  echo "Time: $(date)"
  echo ""
  cd ~/Scholarship-Intelligence-Agent
  python3 -m scholarship_agent stats | jq '{
    total: .opportunities,
    verified: .verification.officially_confirmed,
    unverified: .verification.extracted_unverified,
    conflicting: .verification.conflicting
  }'
  echo ""
  echo "Latest countries:"
  python3 -m scholarship_agent coverage | jq -r '.by_country | to_entries | sort_by(.value) | reverse | .[0:10] | .[] | "\(.key): \(.value)"'
  echo ""
  echo "Press Ctrl+C to stop"
  sleep 30
done
```

Save sebagai `dashboard.sh` dan jalankan:
```bash
chmod +x dashboard.sh
./dashboard.sh
```

---

## ✅ Verification Checklist

Setelah discovery:

- [ ] Cek total: `python3 -m scholarship_agent stats`
- [ ] Lihat per negara: `python3 -m scholarship_agent coverage`
- [ ] Test search: `python3 -m scholarship_agent search --country ID`
- [ ] Rank beasiswa: `python3 -m scholarship_agent rank --top 10`
- [ ] Backup database: `python3 -m scholarship_agent backup`
- [ ] Refresh web: Reload http://localhost:5555

---

## 🎯 Target Realistic

| Waktu | Negara | Beasiswa |
|-------|--------|----------|
| 10 menit | 1-2 negara | 50-150 |
| 30 menit | 3-5 negara | 200-500 |
| 1 jam | 5-10 negara | 500-1000 |
| 2-3 jam | 10-15 negara | 1000-2000 |
| 4-8 jam | 20-30 negara | 3000-8000 |

---

## 📞 Quick Commands Reference

```bash
# Discovery cepat 5 negara prioritas
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent discover --countries ID,JP,KR,AU,SG --levels master --max-links 15

# Stats
python3 -m scholarship_agent stats

# Coverage
python3 -m scholarship_agent coverage

# Search
python3 -m scholarship_agent search --country ID --level master

# Rank
python3 -m scholarship_agent rank --top 20

# Backup
python3 -m scholarship_agent backup
```

---

## 🚀 Recommendation: Start Now!

**Untuk 1000+ beasiswa dalam 1 jam:**

```bash
cd ~/Scholarship-Intelligence-Agent

# Option 1: Script otomatis
./discover_more.sh

# Option 2: Manual command
nohup python3 -m scholarship_agent discover \
  --countries ID,JP,KR,AU,GB,DE,FR,NL,SE,NO,SG,MY,TW,HK \
  --levels master,phd \
  --max-links 25 \
  > ~/discovery.log 2>&1 &

# Monitor
tail -f ~/discovery.log
```

**Lalu reload website:** http://localhost:5555 🎓

---

Selamat mencari beasiswa! 🌏✨
