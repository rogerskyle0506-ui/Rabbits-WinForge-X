# Rabbit's WinForge X (Obsidian Edition)
**Version 1.0 — Complete User Manual for Windows 10, Windows 11 & Windows 12**

Welcome to **Rabbit's WinForge X (Obsidian Edition)** — an all-in-one Windows control center designed in simple, everyday English. Everything runs cleanly on your own PC with zero accounts, zero subscriptions, and zero guesswork. Every built-in setting shows its live **ACTIVE / OFF** status and gives you a **1-Click Undo / Restore Default** button whenever you want to switch back.

---

## 1. Supported Windows Versions

- **Windows 10** (64-bit, including Extended Security Updates / ESU checks)
- **Windows 11** (22H2, 23H2, 24H2, 25H2, 26H1, 26H2+)
- **Future Windows 12** (built strictly with modern native Windows tools — WinGet, PowerShell, DISM, SFC, Registry, and Group Policy)
- **Works on both Desktop PCs and Laptops** (automatically detects laptop batteries and warns you before applying desktop-only power tweaks)

---

## 2. First Launch & 2-Step Guided Setup

When you first double-click **`RabbitsWinForgeX.exe`**, Windows will ask for Administrator permission — click **Yes** so the utility can scan your system and safely apply changes.

You will see the **Guided Setup Screen** with two simple steps on the left:

### Step 1 — Create Safety Backup *(Highly Recommended)*
1. Click **`1. Create Safety Backup`**.
2. WinForge X automatically checks if **Windows System Protection** is turned on for your `C:` drive (turning it on if needed).
3. It creates a fresh **Windows System Restore Point** named **`Rabbits WinForge X Safety Backup`**.
4. It also saves a local **JSON undo snapshot** of your current Windows settings inside your personal backup folder (`Downloads\RabbitsWinForgeX\Backups\`).
5. Watch the **Live Setup Status** box on the right until it says **Safety Backup complete**.

### Step 2 — Install to PC & Open WinForge X
1. Click **`2. Install & Open WinForge X`**.
2. WinForge X installs itself cleanly into **`C:\Program Files\RabbitsWinForgeX\`** along with its custom Skull-Rabbit icon.
3. It automatically creates three convenient shortcuts for you:
   - **Desktop shortcut:** `Rabbit's WinForge X`
   - **Start Menu shortcut:** Open Start and search `Rabbit's WinForge X`
   - **Right-Click → Send To shortcut:** Right-click a file → **Send to** → `Rabbit's WinForge X`
4. The Main Control Center opens automatically.

> **Prefer Portable Mode?** Click **`Open WinForge X Now (Portable)`** to jump straight into the Main App without installing to Program Files. You can always return to the Setup & Backup screen anytime by clicking **`Backup & Setup`** in the top-right corner of the main window.

---

## 3. Where Your Files Live & How to Access Them

WinForge X keeps every file it creates **out in the open** inside your own `Downloads` folder (never buried inside hidden temporary folders).

### How to Open Your WinForge X Folder
1. Open **File Explorer** (press **`Win + E`** on your keyboard).
2. Click **Downloads** on the left sidebar.
3. Open the folder named **`RabbitsWinForgeX`**.

### What Is Inside `Downloads\RabbitsWinForgeX\`

| Folder / File | What It Holds | How You Use It |
| :--- | :--- | :--- |
| **`Backups\`** | Your JSON undo snapshots, original Windows `hosts` backup (`hosts.original.bak`), and exported BitLocker recovery keys | Keep these safe so you can review or restore your original settings anytime. |
| **`Installers\`** | Direct `.exe`, `.msi`, or `.zip` installers downloaded by the Gaming Hub, Security Vault, or App Store | Re-run an installer later or delete old setup files whenever you want to free space. |
| **`Scripts\`** *(and custom sub-folders)* | Any custom `.CMD`, `.BAT`, or `.PS1` admin scripts downloaded through Section 2 | Inspect or re-run your saved admin scripts directly from here. |
| **`Logs\`** | `session.log` (full history of every action you ran) and generated **Battery Health Reports** (`.html`) | Double-click a battery report to view it in your browser, or check `session.log` if you ever want to see what changed. |
| **`custom_scripts.json`** | Your editable list of custom script cards for Section 2 | Edit in Notepad to add your own `.CMD` / `.BAT` / `.PS1` tools and download buttons. |
| **`settings.json`** | Remembers whether you finished the 2-Step Guided Setup | Safe to delete if you want the Guided Setup screen to appear again on next launch. |

**Installed Program Location:** `C:\Program Files\RabbitsWinForgeX\RabbitsWinForgeX.exe`  
**Startup Crash Log (only needed if the app fails to open):** Press **`Win + R`**, type `%TEMP%`, press **Enter**, and look for `RabbitsWinForgeX_startup.log`.

---

## 4. Navigating the Main Control Center

- **Top Header Bar:** Shows your Administrator badge (`ADMINISTRATOR READY`) and a **`Backup & Setup`** button to run a fresh Safety Backup or re-install shortcuts anytime.
- **Left Control Rail:** Click any of the **8 Sections** to switch tools. A glowing crimson bar highlights the section you are currently viewing.
- **Show Pro / Tech Details Switch (Bottom-Left Sidebar):** By default, WinForge X uses plain everyday English. Flip this switch **ON** anytime to reveal exact Windows Registry paths, Group Policy keys, WinGet IDs, `slmgr` technical output, and technical error codes.
- **Bottom Live Status Bar:** Displays what WinForge X is currently working on, your Windows version/build/edition (Desktop or Laptop), and background audio status.
- **Background Soundtrack:** Plays automatically at a comfortable 50% level while the app is open and stops immediately when you close the window.

---

## 5. Complete Guide to All 8 Sections

### Section 1 — System Health, Updates & OS Control Center
- **20-Point Deep Health Scanner:** Click **`Run 20-Point Health Scan`** to check your Windows build, Windows 10 ESU / Windows 11 servicing channel, Windows Update service, Component Store, WinGet, Visual C++ (x64 & x86), .NET 4.8 and .NET 8/9, DirectX 12 & Legacy DirectX, WebView2, GPU driver, TPM 2.0, Secure Boot, BitLocker, Windows Defender, SSD TRIM & free space, Startup bloat count, Telemetry/AI status, and Pending Reboots.
- **Windows 11 Hardware Readiness:** Displays instant **PASS / CHECK** cards for TPM 2.0, Secure Boot, 64-bit CPU, and RAM.
- **Windows Update Master Controls (Reversible):**
  - *Security Updates Only:* Keeps monthly security updates arriving while holding back major yearly feature upgrades for 365 days.
  - *Stop Forced Auto-Reboots:* Stops Windows from restarting your PC while you are signed in.
  - *Pause Windows Updates (35 Days):* Pauses updates for 35 days; click **Undo / Default** to resume early.
  - *1-Click Windows Update Reset:* Stops update services, cleanly refreshes the broken update cache (`SoftwareDistribution` & `catroot2`), and restarts everything.
- **Local `.MSU` / `.CAB` Update Installer:**
  1. Download any official Microsoft `.msu` or `.cab` update file into your **`Downloads`** folder.
  2. Click **`Scan Downloads Folder`** — WinForge X lists it automatically with an **`Install Now`** button.
  3. Or click **`Browse .MSU / .CAB File`** to pick a file from anywhere on your PC and watch the live DISM progress bar.

### Section 2 — License Diagnostics & Modular Admin Script Launcher
- **Live License Inspector:** Click **`Refresh License Status`** to see your Windows edition, license channel (`RETAIL`, `OEM`, `VOLUME`), last 5 characters of your key, and activation status in plain English.
- **Motherboard OEM Key Reader:** Click **`Read Motherboard OEM Key`** to check if your PC came with a factory Windows key baked into its motherboard firmware, then click **`Copy OEM Key`** to copy it cleanly.
- **Official Product Key Controls:** Enter a 25-character key (`XXXXX-XXXXX-XXXXX-XXXXX-XXXXX`) and click **`Apply & Activate Key`** to activate or upgrade your edition, use **`Uninstall / Transfer Key`** before moving a retail license to a new PC, or launch **Windows Activation Settings** / **Phone Activation (`slui 4`)**.
- **Modular Custom Admin Script Launcher:** Run your favorite PowerShell or `.CMD` / `.BAT` tools directly from cards, browse any local script on your PC, or add your own tools without needing any programming (see **Section 6 below** for full instructions).

### Section 3 — Bloatware, AI, Copilot & Recall Remover
- **Windows AI, Copilot & Recall Remover:** Turn off **Windows Recall**, **Copilot**, **Click to Do**, **Notepad/Paint/Edge AI**, and **Typing/Ink Insights** all at once with **`Disable ALL Windows AI`** — or toggle each one separately. Click **`Restore All AI Defaults`** anytime to bring them back.
- **OneDrive, Widgets & Edge Clutter:** Hide Taskbar Widgets/News/Chat, turn off Edge Startup Boost & Sidebar bloat, or disable/uninstall OneDrive (your files already uploaded to OneDrive online remain untouched in your Microsoft account).
- **Smart AppX Bloatware Scanner:**
  1. Click **`Scan Installed Bloat`** to see which pre-installed junk apps are actually on your PC (`INSTALLED` vs `Clean`).
  2. Click **`Select Safe Preset`** (or check/uncheck any apps you want).
  3. Click **`Remove Checked Apps`**. Core essentials — **Microsoft Store, Calculator, Snipping Tool, Photos, Notepad, Paint, Terminal, Audio/GPU Control Panels, and Gaming Services** — are permanently protected so nothing important breaks.

### Section 4 — Extreme Speed, Latency & Performance Engine
- **1-Click Presets:**
  - *Safe Speed Preset:* Turns off Windows Update P2P uploads, trims background Store apps, and reduces unnecessary SSD writes.
  - *Extreme Gaming Desktop:* Unlocks Ultimate Performance power plan, unparks CPU cores, frees Hibernation space, speeds up visual effects, and disables Network Throttling. *(Laptop users will get a battery warning first.)*
  - *Laptop Battery-Safe:* Keeps Balanced power for battery life while trimming background bloat.
  - *Restore Defaults:* Puts every performance switch right back to Windows defaults.
- **Storage & Power Tools:** Run **SSD TRIM (`Optimize-Volume`)**, disable Hibernation to free gigabytes on `C:`, or toggle visual effects.
- **Fast DNS & Low-Latency Network:** Switch active adapters to **Cloudflare (`1.1.1.1`)**, **Quad9 (`9.9.9.9`)**, **AdGuard DNS** (blocks ads at DNS level), or reset to **Automatic (DHCP)**. Also includes **TCP/Nagle Low Latency**, **Network Throttling Index**, and **Full Network Stack Reset** (DNS + Winsock + TCP/IP).
- **Safe Services Optimizer & Startup Manager:** Disable safe optional background services with 1-click Restore, or click **`Scan Startup Apps`** to remove slow auto-start programs.

### Section 5 — Gaming Command Center
- **Reversible FPS & Stutter Switches:** Toggle **Game Mode**, **HAGS** (Hardware-Accelerated GPU Scheduling), **Windowed Game Optimizations**, **Disable MPO** (fixes GPU alt-tab black screens & browser flicker), **VBS / Memory Integrity Gaming Boost** (with clear security vs. FPS guidance), **Disable Game Bar / DVR**, and **Disable Mouse Acceleration (Raw 1:1 Aim)**.
- **Quick Gaming Maintenance:** Clean corrupted **GPU & DirectX Shader Caches** (NVIDIA, AMD, Intel, DirectX), check **DirectStorage & Resizable BAR** readiness, open **Windows Controller Calibration (`joy.cpl`)**, **Repair Xbox & Gaming Services**, or clear **Steam / Epic Games** web caches.
- **All Major Game Launchers & Runtimes Hub:** One-click installs for **Steam, Epic Games, Heroic, Xbox App, Rockstar, Battle.net, EA App, Ubisoft Connect, GOG Galaxy, Prism Launcher, Playnite, ViGEmBus, DS4Windows, Visual C++ AIO (x64 & x86), DirectX June 2010, ISLC, DDU, NVCleanstall, MSI Afterburner, and OBS Studio**.

### Section 6 — Privacy & Security Hardening Vault
- **Reversible Privacy Lockdown:** Lock down **Windows Telemetry & Feedback**, **Advertising ID & Start/Lock Screen/Settings Ads**, **Activity History & CEIP**, **Start Menu Bing Web Search**, and **System Location Tracking**.
- **Security Hardening & BitLocker Backup:** Harden **Windows Defender** (PUA blocker, Network Protection, Safe ASR rules), turn off legacy **SMBv1 / AutoRun / Remote Registry**, and click **`Export BitLocker Key`** to save your `C:` drive recovery key into `Downloads\RabbitsWinForgeX\Backups\`.
- **System-Wide Hosts Blocker:** Block ads, trackers, and malware domains across every browser and app using **StevenBlack** or **HaGeZi Pro**. Your original Windows `hosts` file is backed up automatically — click **`Restore Original Hosts`** anytime to undo.
- **Security Companion Apps:** 1-click installs for **DefenderUI, Simplewall, Safing Portmaster, O&O ShutUp10++, 0patch Agent, Bitwarden, and OpenHashTab**.

### Section 7 — Modern Power Mods, Built-In Tweaks & WinGet App Store
- **16 Built-In 1-Click Offline Tweaks:** Work with zero internet and include live status + 1-click Undo: *Take Ownership, Classic Win10 Right-Click Menu on Win11, Taskbar "End Task", Desktop God Mode Folder, Open Admin Terminal Here, Show File Extensions & Hidden Files, Remove Shortcut Arrows, Verbose Boot/Shutdown, Dark Mode, Taskbar Left Align, Disable Bing Search, Skip Lock Screen, Classic Photo Viewer, Disable Snap Assist, Classic Alt+Tab, and Enable Long File Paths*.
- **Searchable 60+ Curated App Store:** Type in the **Search** box or pick a **Category** (`Desktop & UI Mods`, `System Utilities`, `Browsers`, `Media & Audio`, `Archives & Productivity`, `Gaming`, `Security`) and click **`Install`**. The docked progress bar at the bottom shows live status while you keep browsing.

### Section 8 — Deep Repair Suite & Plain-English Error Translator
- **1-Click Streamed Repairs:** Run **`DISM /RestoreHealth`**, **`SFC /scannow`**, **`Component Store Cleanup`**, **`Check Disk (C: /scan)`**, **`Rebuild Icons + Explorer`**, **`Repair Store & WinGet`**, **`Reset Printer Spooler / Audio / Search`**, and **`Battery Report`** with live scrolling console output and progress bar.
- **Offline Plain-English Error & BSOD Translator:** Type any Windows hex error code (like `0x80070002`, `0xC000007B`, `0x800F081F`) or Blue Screen name (like `VIDEO_TDR_FAILURE`, `MEMORY_MANAGEMENT`, `WHEA`) to immediately see **what it means in plain English** and **exactly how to fix it** — works 100% offline.

---

## 6. How to Add, Edit & Run Your Own Custom Scripts (Section 2)

You can add your own `.CMD`, `.BAT`, or `.PS1` tools right into **Section 2** anytime:

### Option A — Run Any Script File Once
1. Go to **Section 2 — License & Scripts**.
2. Click **`Browse & Run Local .CMD/.BAT/.PS1`**.
3. Pick your script file and confirm — WinForge X launches it in an interactive Administrator console window so you can see all menus and output.

### Option B — Add Permanent Custom Cards (`custom_scripts.json`)
1. In **Section 2**, click **`Edit custom_scripts.json`**.
2. Notepad opens **`Downloads\RabbitsWinForgeX\custom_scripts.json`**.
3. Add a new block inside the `"scripts": [ ... ]` list using one of the three supported modes:
   - **`"powershell_cmd"`** — Runs a PowerShell command in a visible Administrator PowerShell window.
   - **`"download_cmd"`** — Downloads a `.cmd`/`.bat`/`.ps1` from the first working link in `"urls"` into `Downloads\RabbitsWinForgeX\<sub_folder>\<filename>`, then opens it in an interactive console window.
   - **`"browser_url"`** — Opens `"fallback_url"` in your web browser.

**Example Entry You Can Copy & Paste:**
```json
{
  "id": "my_custom_tool",
  "title": "My Custom Admin Tool",
  "category": "Custom Tools",
  "badge": "DOWNLOAD CMD",
  "description": "Downloads and launches my custom admin script cleanly from Downloads.",
  "mode": "download_cmd",
  "sub_folder": "MyTools",
  "filename": "run_tool.cmd",
  "urls": [
    "https://example.com/run_tool.cmd"
  ],
  "command": "",
  "fallback_url": "https://example.com/",
  "elevated": true
}
```
4. Save the file in Notepad, return to WinForge X, and click **`Reload Cards`** — your new button appears immediately!

---

## 7. How to Update or Uninstall Rabbit's WinForge X

### How to Update to a Newer Version
Updating takes 10 seconds and **keeps all of your Backups, Logs, and `custom_scripts.json` intact**:
1. Close Rabbit's WinForge X if it is currently open.
2. Download the new **`RabbitsWinForgeX.exe`**.
3. Double-click the new **`RabbitsWinForgeX.exe`**, click **`Backup & Setup`** in the top-right corner, and click **`2. Install & Open WinForge X`**.
   - *(Or manually copy the new `RabbitsWinForgeX.exe` into `C:\Program Files\RabbitsWinForgeX\` and replace the old file.)*

### How to Undo Changes or Restore a Backup
- **Undo a single tweak:** Go back to that section and click **`Undo / Default`** next to the tweak.
- **Undo a full session:** Press **`Win + R`**, type `rstrui`, press **Enter**, and choose the **`Rabbits WinForge X Safety Backup`** System Restore Point created in Step 1.

### How to Cleanly Uninstall
1. Delete the folder `C:\Program Files\RabbitsWinForgeX\`.
2. Delete the `Rabbit's WinForge X` shortcut from your Desktop (and Start Menu if desired).
3. *(Optional)* Delete `Downloads\RabbitsWinForgeX\` if you no longer need your saved backups, installers, or scripts.

---

## 8. Transparency & Antivirus / SmartScreen Notice

**Rabbit's WinForge X (Obsidian Edition)** is built with open, transparent automation using official Microsoft Windows tools (`DISM`, `SFC`, `PowerShell`, `WinGet`, `powercfg`, and the Windows Registry). Nothing is hidden, locked behind ads, or sent to any tracking server.

Because standalone single-file `.exe` utilities are not signed with an expensive paid corporate certificate and legitimately adjust Windows Updates, Registry policies, and Services, **Windows SmartScreen or third-party antivirus apps may occasionally show a false-positive warning**:

- **If Windows shows "Windows protected your PC":** Click **`More info`** → **`Run anyway`**.
- **If an antivirus flags it:** Verify you downloaded `RabbitsWinForgeX.exe` from the official release, or add `C:\Program Files\RabbitsWinForgeX\` to your antivirus exclusions if you plan to use it regularly.

---

## 9. Quick Troubleshooting FAQ

- **A tweak says "Restart PC to apply":** Settings like HAGS, MPO, VBS/Memory Integrity, and Mouse Acceleration are read by Windows only when signing in or booting. A quick restart applies them cleanly.
- **WinGet install says "Winget not found":** Open **Section 8 — Repair & Errors** and click **`Repair Store & WinGet`**. WinForge X also falls back automatically to direct downloads when WinGet isn't available.
- **My custom script card disappeared after editing `custom_scripts.json`:** Check that there is a comma `,` between every `{ ... }` card block and NO extra trailing comma after the last `}`.
- **Need to re-run Guided Setup?** Click **`Backup & Setup`** in the top-right corner of the main window anytime.
