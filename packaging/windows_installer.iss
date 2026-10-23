; Optional Inno Setup script: turns dist\LongPsych into LongPsych-<version>-setup.exe.
; Build with:  iscc /DAppVersion=0.5.0 packaging\windows_installer.iss
#ifndef AppVersion
  #define AppVersion "0.5.0"
#endif
[Setup]
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\LongPsych.exe
AppId={{6E0C5B53-2C1E-4B57-9D3A-5C8D3E1F4A10}
AppName=LongPsych
AppVersion={#AppVersion}
AppPublisher=LongPsych
DefaultDirName={autopf}\LongPsych
DefaultGroupName=LongPsych
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=LongPsych-{#AppVersion}-setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern
[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Files]
Source: "..\dist\LongPsych\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{group}\LongPsych"; Filename: "{app}\LongPsych.exe"
Name: "{autodesktop}\LongPsych"; Filename: "{app}\LongPsych.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; Flags: unchecked
[Run]
Filename: "{app}\LongPsych.exe"; Description: "启动 LongPsych"; Flags: nowait postinstall skipifsilent
