; Inno Setup script for HHruRedux
; Build: "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\HHruRedux.iss

#define MyAppName "HHruRedux"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "HHruRedux"
#define MyAppExeName "Parser HH.exe"
#define MyDistExeName "Resume Distribution.exe"

[Setup]
AppId={{AFB8C041-C5A8-4CE8-991A-5E26F21BBFAE}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=HHruRedux-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon_parser"; Description: "Create a desktop icon for Parser HH"; GroupDescription: "Additional tasks:"
Name: "desktopicon_distribution"; Description: "Create a desktop icon for Resume Distribution"; GroupDescription: "Additional tasks:"

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\{#MyDistExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "config.example.json"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\HHruRedux\Parser HH"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\HHruRedux\Resume Distribution"; Filename: "{app}\{#MyDistExeName}"
Name: "{autodesktop}\Parser HH"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon_parser
Name: "{autodesktop}\Resume Distribution"; Filename: "{app}\{#MyDistExeName}"; Tasks: desktopicon_distribution

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Parser HH"; Flags: nowait postinstall skipifsilent
