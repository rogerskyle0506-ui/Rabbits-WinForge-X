@echo off
setlocal EnableDelayedExpansion
title Rabbits WinForge X - Emergency Offline & Safe-Mode Rescue Tool
color 0C
echo ===========================================================================
echo   RABBIT'S WINFORGE X (OBSIDIAN EDITION) - EMERGENCY RESCUE KIT
echo ===========================================================================
echo.
echo   This script safely restores stock Windows UI, disables third-party
echo   shell hooks (Windhawk / Open-Shell / ExplorerPatcher), restores your
echo   original hosts file, and resets Explorer policies WITHOUT deleting
echo   any of your personal files.
echo.
echo   Works BOTH offline in Windows Recovery (WinRE / USB Command Prompt)
echo   AND online inside Safe Mode!
echo.
pause

:: Detect if running offline inside WinPE / WinRE (X:\Windows\System32)
set "OFFLINE_MODE=0"
if /I "%SystemDrive%"=="X:" set "OFFLINE_MODE=1"

if "%OFFLINE_MODE%"=="1" goto :OFFLINE_RESCUE

:ONLINE_RESCUE
echo.
echo [ONLINE / SAFE MODE DETECTED] Restoring stock Windows settings on %SystemDrive%...
sc stop Windhawk >nul 2>&1
sc config Windhawk start= demand >nul 2>&1
taskkill /F /IM windhawk.exe >nul 2>&1
taskkill /F /IM StartMenu.exe >nul 2>&1
reg delete "HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}" /f >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\AltTabSettings" /f >nul 2>&1
reg delete "HKLM\SOFTWARE\Microsoft\Windows\Dwm" /v OverlayTestMode /f >nul 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v Shell /t REG_SZ /d "explorer.exe" /f >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v RabbitsWinForgeX_Watchdog /f >nul 2>&1

for /d %%U in ("%SystemDrive%\Users\*") do (
    if exist "%%U\Downloads\RabbitsWinForgeX\Backups\hosts.original.bak" (
        copy /Y "%%U\Downloads\RabbitsWinForgeX\Backups\hosts.original.bak" "%SystemRoot%\System32\drivers\etc\hosts" >nul 2>&1
        echo [OK] Restored original Windows hosts file.
    )
)
echo.
echo [DONE] Stock Windows shell settings restored! Restarting Explorer...
taskkill /F /IM explorer.exe >nul 2>&1
start explorer.exe
echo.
echo You can now reboot normally. Your personal files were NOT touched.
pause
exit /b 0

:OFFLINE_RESCUE
echo.
echo [OFFLINE WINRE / USB RECOVERY MODE DETECTED]
echo Scanning drives C: through Z: for your Windows installation...
set "WIN_DRV="
for %%D in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
    if exist "%%D:\Windows\System32\config\SOFTWARE" (
        if exist "%%D:\Windows\System32\config\SYSTEM" (
            set "WIN_DRV=%%D:"
            goto :FOUND_WIN
        )
    )
)

echo [ERROR] Could not automatically find a Windows folder on drives C:-Z:.
echo If your drive is encrypted with BitLocker, unlock it first with:
echo   manage-bde -unlock C: -RecoveryPassword YOUR-48-DIGIT-KEY
pause
exit /b 1

:FOUND_WIN
echo [FOUND] Offline Windows installation on %WIN_DRV%\Windows
echo.
echo [1/4] Loading offline SYSTEM hive and disabling third-party shell services...
reg load HKLM\WFX_SYS "%WIN_DRV%\Windows\System32\config\SYSTEM"
if !errorlevel!==0 (
    reg add "HKLM\WFX_SYS\ControlSet001\Services\Windhawk" /v Start /t REG_DWORD /d 3 /f >nul 2>&1
    reg add "HKLM\WFX_SYS\ControlSet002\Services\Windhawk" /v Start /t REG_DWORD /d 3 /f >nul 2>&1
    reg unload HKLM\WFX_SYS
    echo       [OK] SYSTEM hive cleaned and unloaded.
) else (
    echo       [WARN] Could not load SYSTEM hive.
)

echo [2/4] Loading offline SOFTWARE hive and restoring stock Winlogon / DWM...
reg load HKLM\WFX_SW "%WIN_DRV%\Windows\System32\config\SOFTWARE"
if !errorlevel!==0 (
    reg add "HKLM\WFX_SW\Microsoft\Windows NT\CurrentVersion\Winlogon" /v Shell /t REG_SZ /d "explorer.exe" /f >nul 2>&1
    reg delete "HKLM\WFX_SW\Microsoft\Windows\Dwm" /v OverlayTestMode /f >nul 2>&1
    reg delete "HKLM\WFX_SW\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons" /v 29 /f >nul 2>&1
    reg unload HKLM\WFX_SW
    echo       [OK] SOFTWARE hive cleaned and unloaded.
) else (
    echo       [WARN] Could not load SOFTWARE hive.
)

echo [3/4] Cleaning per-user shell hooks across user profiles on %WIN_DRV%\Users...
for /d %%U in ("%WIN_DRV%\Users\*") do (
    if exist "%%U\NTUSER.DAT" (
        echo       Checking user: %%~nxU
        reg load HKLM\WFX_USR "%%U\NTUSER.DAT" >nul 2>&1
        if !errorlevel!==0 (
            reg delete "HKLM\WFX_USR\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}" /f >nul 2>&1
            reg delete "HKLM\WFX_USR\Software\Microsoft\Windows\CurrentVersion\Run" /v RabbitsWinForgeX_Watchdog /f >nul 2>&1
            reg delete "HKLM\WFX_USR\Software\Policies\Microsoft\Windows\Explorer" /v DisableSearchBoxSuggestions /f >nul 2>&1
            reg unload HKLM\WFX_USR >nul 2>&1
        )
        if exist "%%U\Downloads\RabbitsWinForgeX\Backups\hosts.original.bak" (
            copy /Y "%%U\Downloads\RabbitsWinForgeX\Backups\hosts.original.bak" "%WIN_DRV%\Windows\System32\drivers\etc\hosts" >nul 2>&1
            echo       [OK] Restored original hosts file from %%~nxU backup.
        )
    )
)

echo [4/4] Moving ExplorerPatcher dxgi.dll aside if present...
if exist "%WIN_DRV%\Windows\dxgi.dll" (
    ren "%WIN_DRV%\Windows\dxgi.dll" "dxgi.dll.wfx_disabled" >nul 2>&1
    echo       [OK] Disabled ExplorerPatcher dxgi.dll cleanly.
)

echo.
echo ===========================================================================
echo   RESCUE COMPLETE! Close this window and click "Continue to Windows"
echo   or type: wpeutil reboot
echo ===========================================================================
pause
exit /b 0
