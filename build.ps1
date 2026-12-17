$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Checked { $cmd = $args[0]; $params = $args[1..($args.Count-1)]; & $cmd @params
  if ($LASTEXITCODE -ne 0) { throw "Failed to run $($args[0])" } }
Checked python -m venv .venv
$python = "$PWD\.venv\Scripts\python.exe"
Checked $python -c "import sys; assert sys.version_info[:2]==(3,11)"
Checked $python -m pip install --only-binary=:all: -r requirements.txt
Checked $python fetch.py
Checked $python quantize.py
Checked $python notices.py
$env:QT_QPA_PLATFORM='offscreen'
Checked $python -m pytest -q tests
Checked $python -m ruff check app tests main.py fetch.py notices.py quantize.py
Remove-Item Env:QT_QPA_PLATFORM
Checked $python -m PyInstaller --clean --noconfirm --onedir --windowed --hidden-import backports.tarfile --name VoiceNoteTranscriber --icon voice.ico --collect-all faster_whisper --collect-all ctranslate2 --collect-all onnxruntime --collect-all av --copy-metadata faster-whisper main.py
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
$version = (Get-Content version.txt -Raw).Trim()
Checked $compiler "/DVoiceNoteVersion=$version" installer\voice.iss
$base = "VoiceNoteTranscriber-Setup-$version"
New-Item -ItemType Directory -Force artifacts | Out-Null
Checked 7z a -tzip -mx0 "artifacts\$base.zip" ".\release\$base.exe" ".\release\$base-*.bin"
foreach ($file in @("release\$base.exe","artifacts\$base.zip")) {
  $hash = (Get-FileHash $file -Algorithm SHA256).Hash
  "$hash  $(Split-Path $file -Leaf)" | Set-Content "artifacts\$(Split-Path $file -Leaf).sha256" -Encoding ascii
}
Checked 7z t "artifacts\$base.zip"
Get-Content "artifacts\$base.zip.sha256"
Get-Content "artifacts\$base.exe.sha256"
