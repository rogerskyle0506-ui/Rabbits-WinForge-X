; Rabbit's WinForge X (Obsidian Edition) — All-in-One Windows 10 / 11 / 12 Installer
; Compiled automatically via Inno Setup 6 on GitHub Actions (windows-latest)

[Setup]
AppId={{B8F4E2A1-7C39-4D8E-9A12-F4C8E71D2A90}
AppName=Rabbit's WinForge X (Obsidian Edition)
AppVersion=1.0.0
AppVerName=Rabbit's WinForge X (Obsidian Edition) v1.0
AppPublisher=Rabbit Productions
DefaultDirName={autopf}\RabbitsWinForgeX
DefaultGroupName=Rabbit's WinForge X
AllowNoIcons=yes
MinVersion=10.0
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
OutputDir=..\dist_installer
OutputBaseFilename=RabbitsWinForgeX-Setup
SetupIconFile=..\assets\rabbit_icon.ico
UninstallDisplayIcon={app}\RabbitsWinForgeX.exe
UninstallDisplayName=Rabbit's WinForge X (Obsidian Edition)
WizardStyle=modern
WizardImageFile=..\assets\ui_cache\wizard_sidebar.bmp
WizardSmallImageFile=..\assets\ui_cache\wizard_small.bmp
InfoBeforeFile=NOTICE.txt
Compression=lzma2/max
SolidCompression=yes
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=auto
DisableReadyPage=no
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Quick Default Install (Recommended - Everything Included)"
Name: "minimal"; Description: "Minimal Install (Core Utility Only)"
Name: "custom"; Description: "Custom Install (Choose Exactly What You Want)"; Flags: iscustom

[Components]
Name: "core"; Description: "Rabbit's WinForge X Core Application (Required)"; Types: full minimal custom; Flags: fixed
Name: "manual"; Description: "Offline Plain-English User Manual (README.md)"; Types: full custom
Name: "scripts"; Description: "Modular Admin Scripts Pack (MAS, Chris Titus WinUtil, Win11Debloat)"; Types: full
Name: "shortcuts"; Description: "Windows Shortcuts Bundle"; Types: full
Name: "shortcuts\desktop"; Description: "Desktop Shortcut"; Types: full
Name: "shortcuts\startmenu"; Description: "Start Menu Folder & Uninstall Shortcut"; Types: full
Name: "shortcuts\sendto"; Description: "Right-Click -> Send To Shortcut"; Types: full

[Tasks]
Name: "restorepoint"; Description: "Create a Windows Safety Restore Point before first launch (Recommended)"; GroupDescription: "Safety Backup:"

[Files]
Source: "..\dist\RabbitsWinForgeX.exe"; DestDir: "{app}"; Flags: ignoreversion; Components: core
Source: "..\assets\rabbit_icon.ico"; DestDir: "{app}"; Flags: ignoreversion; Components: core
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion; Components: manual
Source: "..\data\custom_scripts.json"; DestDir: "{%USERPROFILE}\Downloads\RabbitsWinForgeX"; Flags: onlyifdoesntexist; Components: scripts

[Icons]
Name: "{autodesktop}\Rabbit's WinForge X"; Filename: "{app}\RabbitsWinForgeX.exe"; IconFilename: "{app}\rabbit_icon.ico"; Comment: "Rabbit's WinForge X (Obsidian Edition)"; Components: shortcuts\desktop
Name: "{group}\Rabbit's WinForge X"; Filename: "{app}\RabbitsWinForgeX.exe"; IconFilename: "{app}\rabbit_icon.ico"; Comment: "Rabbit's WinForge X (Obsidian Edition)"; Components: shortcuts\startmenu
Name: "{group}\User Manual (README)"; Filename: "{app}\README.md"; Components: shortcuts\startmenu and manual
Name: "{group}\Uninstall Rabbit's WinForge X"; Filename: "{uninstallexe}"; Components: shortcuts\startmenu
Name: "{usersendto}\Rabbit's WinForge X"; Filename: "{app}\RabbitsWinForgeX.exe"; IconFilename: "{app}\rabbit_icon.ico"; Components: shortcuts\sendto

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""try {{ Enable-ComputerRestore -Drive 'C:\' }} catch {{}}; $k='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'; if (Test-Path $k) {{ Set-ItemProperty -Path $k -Name 'SystemRestorePointCreationFrequency' -Type DWord -Value 0 -Force }}; Checkpoint-Computer -Description 'Rabbits WinForge X Setup Backup' -RestorePointType 'MODIFY_SETTINGS'"""; StatusMsg: "Creating Windows Safety Restore Point (15-30 seconds)..."; Flags: runhidden waituntilterminated; Tasks: restorepoint
Filename: "{app}\RabbitsWinForgeX.exe"; Description: "Launch Rabbit's WinForge X (Obsidian Edition)"; Flags: nowait postinstall shellexec
Filename: "{app}\README.md"; Description: "View Plain-English User Manual (README)"; Flags: nowait postinstall shellexec unchecked; Components: manual

[UninstallDelete]
Type: files; Name: "{app}\installed_by_setup.json"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  MarkerPath: String;
  ScriptsFlag: String;
  JsonContent: String;
begin
  if CurStep = ssPostInstall then
  begin
    MarkerPath := ExpandConstant('{app}\installed_by_setup.json');
    if WizardIsComponentSelected('scripts') then
      ScriptsFlag := 'true'
    else
      ScriptsFlag := 'false';
    JsonContent := '{' + #13#10 +
      '  "installed_by_setup": true,' + #13#10 +
      '  "include_scripts": ' + ScriptsFlag + #13#10 +
      '}' + #13#10;
    SaveStringToFile(MarkerPath, JsonContent, False);
  end;
end;
