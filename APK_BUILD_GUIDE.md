# Expense Tracker - Android APK Build Guide

## 📱 Option A: Cloud Build (Recommended - Easiest)

Use GitHub Actions to build the APK automatically in the cloud. No local Android SDK needed.

### Steps:

1. **Upload project to GitHub**
   - Create a GitHub account (if you don't have one)
   - Create a new repository
   - Push this project to GitHub

2. **Create GitHub Actions Workflow**
   - In your GitHub repo, create `.github/workflows/build-apk.yml` with the content below
   - This will automatically build the APK when you push changes

3. **Download APK**
   - Go to Actions tab in GitHub
   - Find the completed workflow
   - Download the APK artifact

---

## 📱 Option B: Local Build (Requires Setup)

### Prerequisites:
- **Java Development Kit (JDK)** 11 or higher
- **Android SDK** (Android Studio or command-line tools)
- **Android NDK** (required by Flet)

### Setup Steps:

1. **Install Java Development Kit (JDK)**
   ```
   Download from: https://www.oracle.com/java/technologies/downloads/
   Install JDK 11 or later
   ```

2. **Install Android SDK**
   ```
   Download Android Studio from: https://developer.android.com/studio
   Run installer and complete setup
   Select Android SDK, Build Tools, Android 12+ API levels
   ```

3. **Set Environment Variables**
   ```
   ANDROID_HOME = C:\Users\shehzan\AppData\Local\Android\Sdk
   JAVA_HOME = C:\Program Files\Java\jdk-XX
   Add to PATH: %ANDROID_HOME%\tools, %ANDROID_HOME%\platform-tools
   ```

4. **Install Build Tools**
   ```
   cd 'c:\Users\shehzan\Desktop\EXPENSE TRACKER'
   .\.venv\Scripts\pip install --upgrade flet-cli PyYAML cryptography
   ```

5. **Build APK**
   ```
   cd 'c:\Users\shehzan\Desktop\EXPENSE TRACKER'
   .\.venv\Scripts\flet build apk
   ```
   
   APK will be saved in: `build/outputs/app/release/expense_tracker.apk`

---

## 📱 Installation on Android Phone

Once you have the APK:

1. **Enable Unknown Sources**
   - Settings → Security → Unknown Sources (Enable)
   - OR Settings → Apps & Notifications → Special App Access → Install Unknown Apps → Browser

2. **Transfer APK to Phone**
   - Via USB cable
   - Via email/cloud storage
   - Via QR code sharing tool

3. **Install APK**
   - Open file manager on phone
   - Navigate to APK file
   - Tap to install
   - Grant permissions when prompted

4. **Launch App**
   - Find "Expense Tracker" in app drawer
   - Tap to launch

---

## ⚠️ Important Notes:

- The app stores expenses in `~/.expense_tracker/expenses.db` on the device
- Database is persistent between app launches
- Requires Android 7.0+ for best compatibility

---

## Need Help?

Recommended approach:
1. Try **Option A (Cloud Build)** first - it's the easiest
2. If you prefer local build, follow **Option B** step-by-step

Which option would you like to proceed with?
