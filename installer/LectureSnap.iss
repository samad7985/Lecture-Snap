#define MyAppName "Lecture Snap"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Lecture Snap"

[Setup]
AppId={{8D3A4B91-6F27-4E52-9C31-7A6D2B8F105C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Lecture Snap
DefaultGroupName=Lecture Snap
OutputDir=.
OutputBaseFilename=Lecture-Snap-Setup
SetupIconFile=..\assets\app_icon.ico
UninstallDisplayIcon={app}\Lecture Snap.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Tasks]
Name: "desktopicon"; Description: "Create a Desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checkedonce

[Files]
Source: "..\dist\Lecture Snap.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Lecture Snap"; Filename: "{app}\Lecture Snap.exe"
Name: "{autodesktop}\Lecture Snap"; Filename: "{app}\Lecture Snap.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Lecture Snap.exe"; Description: "Launch Lecture Snap"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: dirifempty; Name: "{app}"