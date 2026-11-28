# 🚀 Quick Start: Build Android APK for Expense Tracker

## Fastest Way - Cloud Build (GitHub Actions)

### Step 1: Create GitHub Account & Repository
1. Go to https://github.com/signup (create free account if needed)
2. Create a new repository (name it "expense-tracker")
3. Clone or upload this project folder to GitHub

### Step 2: GitHub Actions Will Auto-Build
1. Push code to GitHub (via git or web upload)
2. GitHub Actions automatically triggers
3. Wait ~5-10 minutes for build to complete

### Step 3: Download Your APK
1. Go to your GitHub repo → **Actions** tab
2. Find the "Build Android APK" workflow
3. Click the latest run
4. Download "expense-tracker-apk" artifact
5. You now have the APK file!

### Step 4: Install on Phone
1. Transfer APK to Android phone (USB/Email/Cloud/AirDrop)
2. Settings → Unknown Sources (Enable)
3. Open file manager → find APK → tap to install
4. Done! Launch "Expense Tracker" app

---

## Alternative: Local Build (Advanced)

If you prefer building locally (requires more setup):

1. Install **Android Studio** + **Java JDK**
2. Set `ANDROID_HOME` and `JAVA_HOME` environment variables
3. Run: `flet build apk` in project folder
4. APK saved in `build/outputs/app/release/expense_tracker.apk`

For detailed instructions, see **APK_BUILD_GUIDE.md**

---

## ❓ FAQ

**Q: Do I need a computer running to use the app?**  
A: No! Once installed on your phone, the app works standalone. The database is stored on your phone.

**Q: Can I sync across devices?**  
A: Not currently, but you can export CSV/PDF and re-import.

**Q: Which Android versions are supported?**  
A: Android 7.0 (API 24) and above recommended.

**Q: How large is the APK?**  
A: Approximately 40-60 MB

**Q: Is my data private?**  
A: Yes! All data is stored locally on your device. Nothing is sent to external servers.

---

## 📞 Support

Prefer **Option A (Cloud Build)**? It's literally 3 steps and requires no local setup!

Need help? Check the full guide in **APK_BUILD_GUIDE.md**
