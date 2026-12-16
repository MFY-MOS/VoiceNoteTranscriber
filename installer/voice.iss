#define Name "Voice Note Transcriber"
[Setup]
AppId={{F8A78E6C-49D1-4E40-BE3F-6E3E33DF5157}
AppName={#Name}
AppVersion={#VoiceNoteVersion}
DefaultDirName={localappdata}\Programs\{#Name}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\release
OutputBaseFilename=VoiceNoteTranscriber-Setup-{#VoiceNoteVersion}
SetupIconFile=..\voice.ico
UninstallDisplayIcon={app}\VoiceNoteTranscriber.exe
Compression=zip/1
DiskSpanning=yes
DiskSliceSize=1500000000
SlicesPerDisk=1
WizardStyle=modern
DisableProgramGroupPage=yes
[Files]
Source: "..\dist\VoiceNoteTranscriber\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\models\*"; DestDir: "{app}\models"; Flags: recursesubdirs ignoreversion nocompression
Source: "..\version.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\voice.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\{#Name}"; Filename: "{app}\VoiceNoteTranscriber.exe"
Name: "{userdesktop}\{#Name}"; Filename: "{app}\VoiceNoteTranscriber.exe"
[UninstallDelete]
Type: files; Name: "{localappdata}\VoiceNoteTranscriber\options.ini"
Type: files; Name: "{localappdata}\VoiceNoteTranscriber\pending.json"
Type: files; Name: "{localappdata}\VoiceNoteTranscriber\errors.log"
Type: files; Name: "{localappdata}\VoiceNoteTranscriber\last-error.txt"
Type: files; Name: "{localappdata}\VoiceNoteTranscriber\app.lock"
Type: dirifempty; Name: "{localappdata}\VoiceNoteTranscriber"
