#ifndef AppVersion
#define AppVersion "0.2.0"
#endif

[Setup]
AppId={{B34D87C9-6C11-43AC-861A-22788A0816A7}
AppName=Webtoon Studio
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Webtoon Studio
DefaultGroupName=Webtoon Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=Webtoon-Studio-Setup-Windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Webtoon Studio.exe

[Files]
Source: "..\dist\Webtoon Studio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Webtoon Studio"; Filename: "{app}\Webtoon Studio.exe"
Name: "{userdesktop}\Webtoon Studio"; Filename: "{app}\Webtoon Studio.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\Webtoon Studio.exe"; Description: "Open Webtoon Studio"; Flags: nowait postinstall skipifsilent
