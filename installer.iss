; LCG Jukebox PC - Animated Installer Script (Inno Setup)
[Setup]
AppName=LGC Jukebox
AppVersion=V1.0
AppPublisher=by.Anonim 12/2026 - Abang R
DefaultDirName={autopf32}\Jukebox-PC
DisableDirPage=yes
DefaultGroupName=LGC Jukebox
OutputDir=dist
OutputBaseFilename=Setup-LCGJukebox-PC
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\LCGJukebox.exe
PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\LCGJukebox.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\LGC Jukebox"; Filename: "{app}\LCGJukebox.exe"; WorkingDir: "{app}"; IconFilename: "{app}\LCGJukebox.exe"; IconIndex: 0
Name: "{group}\LGC Jukebox"; Filename: "{app}\LCGJukebox.exe"; WorkingDir: "{app}"; IconFilename: "{app}\LCGJukebox.exe"; IconIndex: 0

[Run]
Filename: "ie4uinit.exe"; Parameters: "-show"; Flags: runhidden nowait; StatusMsg: "Refreshing icon cache..."

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    WizardForm.ProgressGauge.Style := npbstMarquee;
  end
  else if CurStep = ssPostInstall then
  begin
    WizardForm.ProgressGauge.Style := npbstNormal;
    WizardForm.ProgressGauge.Position := WizardForm.ProgressGauge.Max;
  end;
end;
