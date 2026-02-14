; Harry Command Assistant - Inno Setup Script
; Inno Setup 6 用

[Setup]
AppName=Harry Command Assistant
AppVersion=1.0
AppPublisher=Harry Project
DefaultDirName={localappdata}\Harry Command Assistant
DefaultGroupName=Harry Command Assistant
UninstallDisplayIcon={app}\beagle_icon.ico
OutputDir=Output
OutputBaseFilename=HarryCommandAssistant_Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
SetupIconFile=beagle_icon.ico
WizardStyle=modern

[Languages]
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[Tasks]
Name: "desktopicon"; Description: "デスクトップにショートカットを作成"; GroupDescription: "追加オプション:"; Flags: unchecked

[Files]
Source: "dist\Harry Command Assistant.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "sample_config.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "beagle_icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "COMPLETE_SETUP.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Harry Command Assistant"; Filename: "{app}\Harry Command Assistant.exe"; IconFilename: "{app}\beagle_icon.ico"
Name: "{group}\アンインストール"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Harry Command Assistant"; Filename: "{app}\Harry Command Assistant.exe"; IconFilename: "{app}\beagle_icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\Harry Command Assistant.exe"; Description: "Harry Command Assistantを起動"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if not FileExists(ExpandConstant('{app}\config.json')) then
    begin
      CopyFile(ExpandConstant('{app}\sample_config.json'), ExpandConstant('{app}\config.json'), False);
    end;
  end;
end;

[UninstallDelete]
; アンインストール時にアプリファイルのみ削除。ユーザーデータ(config.json, script_cache等)は保持
Type: files; Name: "{app}\Harry Command Assistant.exe"
Type: files; Name: "{app}\sample_config.json"
Type: files; Name: "{app}\beagle_icon.ico"
Type: files; Name: "{app}\README.md"
Type: files; Name: "{app}\COMPLETE_SETUP.md"
