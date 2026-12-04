# 🌙 Panduan Automation Discovery - Scholarship Intelligence Agent

## 🎯 OVERVIEW

Sistem otomatis untuk menambah beasiswa **setiap malam** pukul **02:00 AM**.

**Target:**
- ✅ **50-200 beasiswa baru** setiap malam
- ✅ **Update deadline** otomatis
- ✅ **Verifikasi** existing records
- ✅ **Backup** database sebelum discovery
- ✅ **Log** lengkap setiap run

---

## 📊 ESTIMASI HASIL

### **Per Hari (Nightly Run):**
```
Waktu: 1-2 jam (02:00 - 04:00 AM)
Negara: 29 negara prioritas
Beasiswa baru: 50-200
Update deadline: 100-500
Total growth: ~1,000 beasiswa/minggu
```

### **Per Bulan:**
```
30 hari × 50 beasiswa = 1,500+ beasiswa baru minimum
30 hari × 200 beasiswa = 6,000+ beasiswa baru maksimum
Rata-rata: ~3,000 beasiswa baru/bulan
```

### **Negara yang Di-discover Setiap Malam:**

**Asia (12 negara):**
- 🇮🇩 Indonesia
- 🇯🇵 Jepang
- 🇰🇷 Korea
- 🇨🇳 China
- 🇹🇼 Taiwan
- 🇭🇰 Hong Kong
- 🇸🇬 Singapura
- 🇲🇾 Malaysia
- 🇹🇭 Thailand
- 🇻🇳 Vietnam
- 🇵🇭 Filipina

**Oceania (2 negara):**
- 🇦🇺 Australia
- 🇳🇿 Selandia Baru

**Eropa (13 negara):**
- 🇬🇧 UK
- 🇩🇪 Jerman
- 🇫🇷 Perancis
- 🇳🇱 Belanda
- 🇧🇪 Belgia
- 🇸🇪 Swedia
- 🇳🇴 Norwegia
- 🇩🇰 Denmark
- 🇫🇮 Finlandia
- 🇨🇭 Swiss
- 🇦🇹 Austria
- 🇮🇹 Italia
- 🇪🇸 Spanyol
- 🇵🇹 Portugal

**Amerika (2 negara):**
- 🇺🇸 Amerika
- 🇨🇦 Kanada

**Adapter Sources:**
- 🇩🇪 DAAD (200-500 beasiswa)
- 🇪🇺 Erasmus Mundus (50-150 beasiswa)
- 🇪🇺 EURAXESS (100-300 beasiswa)
- 🇫🇷 Campus France (80-200 beasiswa)

---

## 🚀 QUICK START

### **1. Test Discovery (Recommended First!):**

```bash
cd ~/Scholarship-Intelligence-Agent

# Quick test (5 minutes)
./test_discovery.sh

# Output: akan menambah 5-20 beasiswa dari Indonesia, Jepang, Korea
```

### **2. Install Nightly Automation:**

```bash
cd ~/Scholarship-Intelligence-Agent

# Install cron job (runs at 2 AM every night)
./install_nightly_cron.sh

# Input 'y' untuk confirm
```

### **3. Verify Installation:**

```bash
# Check cron job
crontab -l

# Should show:
# 0 2 * * * /Users/helmislayer/Scholarship-Intelligence-Agent/nightly_discovery.sh ...
```

---

## 📋 CARA KERJA NIGHTLY DISCOVERY

### **Proses Otomatis (Setiap Malam 02:00 AM):**

**1. Backup Database** (5 detik)
   - Backup catalog.db dan private.db
   - Stored di ~/scholarship_backups/

**2. Check Current Stats** (2 detik)
   - Count beasiswa saat ini
   - Baseline untuk comparison

**3. Priority Countries Discovery** (40-60 menit)
   - 29 negara prioritas
   - Level: Bachelor, Master, PhD, Postdoc
   - Max 25 links per site

**4. Adapter Discovery** (20-40 menit)
   - DAAD (Germany)
   - Erasmus Mundus (EU)
   - EURAXESS (EU)
   - Campus France (France)

**5. Refresh Existing Records** (10-20 menit)
   - Update deadlines yang berubah
   - Verify existing records
   - Mark closed scholarships

**6. Verification Check** (5-10 menit)
   - Check data quality
   - Resolve conflicts
   - Mark verified records

**7. Generate Report** (5 detik)
   - Summary JSON
   - Before/after stats
   - Log file location

**8. Cleanup** (2 detik)
   - Remove logs > 30 days
   - Optimize database

**Total waktu:** ~1-2 jam

---

## 📊 MONITORING

### **View Last Run Log:**

```bash
# Latest log
ls -lt ~/scholarship_logs/nightly_discovery_*.log | head -1

# View last 100 lines
tail -100 ~/scholarship_logs/nightly_discovery_$(ls -t ~/scholarship_logs/ | grep nightly_discovery | head -1)

# View real-time (if running)
tail -f ~/scholarship_logs/nightly_cron.log
```

### **Check Summary Reports:**

```bash
# Latest summary
cat ~/scholarship_logs/summary_*.json | jq '.' | tail -20

# Example output:
# {
#   "date": "20241127_020000",
#   "before_count": 7169,
#   "after_count": 7284,
#   "new_scholarships": 115,
#   "status": "success"
# }
```

### **Dashboard Script:**

```bash
#!/bin/bash
# Save as ~/scholarship_dashboard.sh

cd ~/Scholarship-Intelligence-Agent

echo "═══════════════════════════════════════════════════════════"
echo "    📊 SCHOLARSHIP DATABASE DASHBOARD"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Current stats
echo "Current Statistics:"
python3 -m scholarship_agent stats | jq '{
  total: .opportunities,
  open: .present.deadline_any,
  verified: .verification.officially_confirmed
}'

echo ""
echo "Last 5 Discovery Runs:"
ls -lt ~/scholarship_logs/summary_*.json | head -5 | while read -r file; do
    echo "---"
    cat "$file" | jq '{date, new_scholarships, after_count}'
done

echo ""
echo "Total logs: $(ls ~/scholarship_logs/nightly_discovery_*.log 2>/dev/null | wc -l)"
echo ""
```

---

## 🔧 MANAGEMENT COMMANDS

### **Manual Run (Test):**

```bash
# Run discovery manually (without waiting for 2 AM)
cd ~/Scholarship-Intelligence-Agent
./nightly_discovery.sh

# Or test with specific countries
./test_discovery.sh
```

### **Check Cron Status:**

```bash
# View all cron jobs
crontab -l

# Check if nightly discovery is scheduled
crontab -l | grep nightly_discovery
```

### **Edit Cron Schedule:**

```bash
# Edit crontab
crontab -e

# Change schedule (example: 3 AM instead of 2 AM)
# 0 3 * * * /path/to/nightly_discovery.sh ...

# Or every 2 days at 2 AM:
# 0 2 */2 * * /path/to/nightly_discovery.sh ...
```

### **Temporarily Disable:**

```bash
# Disable without uninstalling
crontab -l | sed 's/^0 2/#0 2/' | crontab -

# Re-enable
crontab -l | sed 's/^#0 2/0 2/' | crontab -
```

### **Uninstall Completely:**

```bash
cd ~/Scholarship-Intelligence-Agent
./uninstall_nightly_cron.sh
```

---

## 📈 GROWTH PROJECTION

### **Starting Point (Now):**
```
Total: 7,169 beasiswa
Open: 693
Countries: 124
```

### **After 1 Week:**
```
New: ~350-700 beasiswa
Total: ~7,500-7,900
Growth: +5-10%
```

### **After 1 Month:**
```
New: ~1,500-6,000 beasiswa
Total: ~8,700-13,200
Growth: +20-80%
```

### **After 3 Months:**
```
New: ~4,500-18,000 beasiswa
Total: ~11,700-25,200
Growth: +60-250%
```

### **After 6 Months:**
```
New: ~9,000-36,000 beasiswa
Total: ~16,200-43,200
Growth: +125-500%
```

---

## ⚙️ CUSTOMIZATION

### **Change Discovery Countries:**

Edit `nightly_discovery.sh`:

```bash
# Line 73: Add or remove countries
PRIORITY_COUNTRIES="ID,JP,KR,..."  # Edit this line
```

### **Change Discovery Time:**

```bash
# Default: 2 AM
# To change to 3 AM:
./uninstall_nightly_cron.sh
# Then edit install script line: 0 2 * * * → 0 3 * * *
./install_nightly_cron.sh
```

### **Change Max Links (Speed vs Coverage):**

Edit `nightly_discovery.sh`:

```bash
# Line 95: Adjust max-links
--max-links 25  # Lower = faster, Higher = more coverage
                # Recommended: 15-30
```

### **Add Email Notifications:**

**Setup (macOS):**

```bash
# Install mailutils (optional)
brew install mailutils

# Or use built-in mail command
# Edit nightly_discovery.sh line 174:
echo "Discovery report..." | mail -s "Report" "your@email.com"
```

---

## 🛠️ TROUBLESHOOTING

### **1. Cron Not Running?**

**Check cron service:**
```bash
# Check if cron is active
ps aux | grep cron

# Check system logs
tail -f /var/log/system.log | grep cron
```

**Common issues:**
- macOS: Need to allow Terminal in System Preferences → Privacy → Full Disk Access
- Permissions: Script must be executable (chmod +x)

**Fix:**
```bash
# Re-install with correct permissions
cd ~/Scholarship-Intelligence-Agent
chmod +x nightly_discovery.sh
./install_nightly_cron.sh
```

---

### **2. Discovery Fails?**

**Check logs:**
```bash
tail -100 ~/scholarship_logs/nightly_discovery_*.log
```

**Common errors:**
- Network timeout → Retry next night (auto-handled)
- Rate limited → Script has built-in backoff
- Database locked → Server might be running (stop server during discovery)

**Fix:**
```bash
# Stop server during discovery
pkill -f "scholarship_agent serve"

# Run discovery
./nightly_discovery.sh

# Restart server
python3 -m scholarship_agent serve --port 5555 &
```

---

### **3. No New Scholarships?**

**Possible reasons:**
- Already discovered (duplicates)
- Sources temporarily down
- No new postings today

**Check:**
```bash
# View discovery log details
grep "discovered" ~/scholarship_logs/nightly_discovery_*.log | tail -20

# Check if sources are healthy
python3 -m scholarship_agent sources --check
```

---

### **4. Logs Taking Too Much Space?**

**Check size:**
```bash
du -sh ~/scholarship_logs/
```

**Cleanup:**
```bash
# Remove logs older than 7 days
find ~/scholarship_logs/ -name "*.log" -mtime +7 -delete

# Keep only last 10 logs
ls -t ~/scholarship_logs/nightly_discovery_*.log | tail -n +11 | xargs rm -f
```

**Auto cleanup is built-in** (keeps last 30 days)

---

## 📊 PERFORMANCE TIPS

### **1. Optimize Discovery Speed:**

```bash
# Edit nightly_discovery.sh:

# Option A: Reduce max-links (faster, less coverage)
--max-links 15  # Instead of 25

# Option B: Disable sitemaps (faster)
--no-sitemaps

# Option C: Skip adapters (much faster)
# Comment out lines 101-116 in nightly_discovery.sh
```

### **2. Run During Low Usage:**

Default 2 AM is good, but adjust if needed:
```bash
# If Mac sleeps at night, change to evening:
# 0 20 * * *  = 8 PM
# 0 22 * * *  = 10 PM
```

### **3. Prioritize Specific Countries:**

```bash
# Edit PRIORITY_COUNTRIES in nightly_discovery.sh
# Put your target countries first:
PRIORITY_COUNTRIES="ID,JP,KR,AU,US,GB,DE,..."
```

---

## ✅ BEST PRACTICES

### **1. Monitor Weekly:**

```bash
# Check growth every week
cd ~/Scholarship-Intelligence-Agent
python3 -m scholarship_agent stats

# Compare with last week
cat ~/scholarship_logs/summary_*.json | jq '.after_count' | tail -7
```

### **2. Backup Regularly:**

```bash
# Manual backup before major changes
python3 -m scholarship_agent backup

# Check backups
python3 -m scholarship_agent backups
```

### **3. Keep System Updated:**

```bash
# Update dependencies monthly
cd ~/Scholarship-Intelligence-Agent
pip install --upgrade -r requirements.txt

# Check for schema changes
python3 -m scholarship_agent security-status
```

### **4. Review Logs Monthly:**

```bash
# Check for recurring errors
grep -i "error" ~/scholarship_logs/nightly_discovery_*.log | sort | uniq -c

# Check success rate
grep "COMPLETED" ~/scholarship_logs/nightly_discovery_*.log | wc -l
```

---

## 📋 CHECKLIST

### **Initial Setup:**
- [ ] Test discovery manually: `./test_discovery.sh`
- [ ] Install cron job: `./install_nightly_cron.sh`
- [ ] Verify installation: `crontab -l`
- [ ] Check first run next morning: `tail ~/scholarship_logs/nightly_discovery_*.log`

### **Weekly Maintenance:**
- [ ] Check growth: `python3 -m scholarship_agent stats`
- [ ] Review logs: `tail -100 ~/scholarship_logs/nightly_discovery_*.log`
- [ ] Verify backups: `ls -lh ~/scholarship_backups/`

### **Monthly Maintenance:**
- [ ] Check log disk usage: `du -sh ~/scholarship_logs/`
- [ ] Review error patterns: `grep ERROR ~/scholarship_logs/*.log`
- [ ] Update dependencies: `pip install --upgrade -r requirements.txt`
- [ ] Test manual discovery: `./test_discovery.sh`

---

## 🎯 QUICK COMMANDS REFERENCE

```bash
# Install automation
cd ~/Scholarship-Intelligence-Agent
./install_nightly_cron.sh

# Test discovery
./test_discovery.sh

# View cron jobs
crontab -l

# View latest log
tail -100 ~/scholarship_logs/nightly_discovery_$(ls -t ~/scholarship_logs/ | grep nightly | head -1)

# Check stats
python3 -m scholarship_agent stats

# Manual run
./nightly_discovery.sh

# Uninstall
./uninstall_nightly_cron.sh
```

---

## 🎉 EXPECTED RESULTS

**Setelah Setup Automation:**

✅ **Automatic Growth:** 50-200 beasiswa baru setiap malam  
✅ **Updated Data:** Deadline dan info ter-update otomatis  
✅ **Hands-off:** Tidak perlu manual discovery lagi  
✅ **Logged:** Semua activity tercatat di log files  
✅ **Backed Up:** Auto backup sebelum setiap run  
✅ **Scalable:** Database terus bertambah otomatis  

**Dalam 1 Bulan:**
- Total beasiswa: **~10,000+** (dari 7,169)
- Negara: **124** (unchanged)
- Open scholarships: **1,000+** (dari 693)
- Growth: **+40-80%**

**Dalam 6 Bulan:**
- Total beasiswa: **~20,000-40,000**
- Comprehensive coverage di semua 124 negara
- Growth: **+180-450%**

---

## 📞 SUPPORT

**Jika ada masalah:**

1. Check logs: `tail ~/scholarship_logs/nightly_discovery_*.log`
2. Test manual: `./test_discovery.sh`
3. Verify cron: `crontab -l`
4. Check process: `ps aux | grep scholarship`

**Documentation:**
- `AUTOMATION_GUIDE.md` - File ini
- `SERVER_PRODUCTION_READY.md` - Server guide
- `MULAI_DISINI.md` - Overview sistem

---

**Setup sekarang untuk growth otomatis! 🚀🎓**
