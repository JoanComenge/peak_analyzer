; Instal·lador de Windows de PEAK_ANALYZER (només la interfície gràfica).
; Es compila amb Inno Setup 6 després d'executar PyInstaller, que deixa
; l'executable a ../dist/PeakAnalyzer/. Ús:
;   ISCC.exe /DMyAppVersion=0.1.0 installer\peak_analyzer.iss

#ifndef MyAppVersion
  #define MyAppVersion "0.1.0"
#endif
#define MyAppName "Peak Analyzer"
#define MyAppExeName "PeakAnalyzer.exe"

[Setup]
AppId={{87343FF4-F425-45B1-BDC2-048F525E030A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=Joan Comenge
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=output
OutputBaseFilename=PeakAnalyzer-Setup-{#MyAppVersion}
SetupIconFile=..\peak_analyzer\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "catalan"; MessagesFile: "compiler:Languages\Catalan.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crea una icona a l'escriptori"; GroupDescription: "Accessos directes:"; Flags: checkedonce

[Files]
Source: "..\dist\PeakAnalyzer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Obre {#MyAppName}"; Flags: nowait postinstall skipifsilent
