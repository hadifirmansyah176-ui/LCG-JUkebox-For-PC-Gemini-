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
Name: "indonesian"; MessagesFile: "compiler:Languages\Indonesian.isl"

[Files]
Source: "dist\LCGJukebox.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\LGC Jukebox"; Filename: "{app}\LCGJukebox.exe"; WorkingDir: "{app}"; IconFilename: "{app}\LCGJukebox.exe"
Name: "{group}\LGC Jukebox"; Filename: "{app}\LCGJukebox.exe"; WorkingDir: "{app}"

[Code]
var
  InstallGauge: TNewProgressBar;
  InstallAnimTimer: LongInt;
  AnimTick: Integer;

procedure OnAnimTimer(Sender: TObject);
begin
  if InstallGauge <> nil then
  begin
    AnimTick := (AnimTick + 4) mod 101;
    InstallGauge.Position := AnimTick;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    WizardForm.ProgressGauge.Visible := False;
    InstallGauge := TNewProgressBar.Create(WizardForm);
    InstallGauge.Parent := WizardForm.InstallingPage;
    InstallGauge.Left := WizardForm.ProgressGauge.Left;
    InstallGauge.Top := WizardForm.ProgressGauge.Top;
    InstallGauge.Width := WizardForm.ProgressGauge.Width;
    InstallGauge.Height := WizardForm.ProgressGauge.Height + 6;
    InstallGauge.Min := 0;
    InstallGauge.Max := 100;
    AnimTick := 0;
    InstallAnimTimer := SetTimer(0, 0, 60, CreateCallback(@OnAnimTimer));
  end
  else if CurStep = ssPostInstall then
  begin
    if InstallAnimTimer <> 0 then
    begin
      KillTimer(0, InstallAnimTimer);
      InstallAnimTimer := 0;
    end;
    if InstallGauge <> nil then
      InstallGauge.Position := 100;
  end;
end;
