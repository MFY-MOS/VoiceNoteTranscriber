$ErrorActionPreference='Stop'
$version=(Get-Content version.txt -Raw).Trim()
$setup=(Resolve-Path "release\VoiceNoteTranscriber-Setup-$version.exe").Path
$folder="$env:LOCALAPPDATA\Programs\Voice Note Transcriber"
$exe="$folder\VoiceNoteTranscriber.exe"
$state="$env:LOCALAPPDATA\VoiceNoteTranscriber"
$reg='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{F8A78E6C-49D1-4E40-BE3F-6E3E33DF5157}_is1'
function RunChecked($program,$parameters) {
 $job=Start-Process -FilePath $program -ArgumentList $parameters -Wait -PassThru
 if ($job.ExitCode -ne 0) {throw "$program failed $($job.ExitCode)"}
}
if ((Test-Path $folder) -or (Test-Path $state)) {throw 'Use a clean disposable runner'}
$flags='/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER'
RunChecked $setup $flags
$env:HTTP_PROXY=$env:HTTPS_PROXY=$env:ALL_PROXY='http://127.0.0.1:9'
$rule="Voice test $([guid]::NewGuid())"
New-NetFirewallRule -DisplayName $rule -Direction Outbound -Program $exe -Action Block | Out-Null
try {
 $out=(New-Item -ItemType Directory -Path "$env:RUNNER_TEMP\voicetest").FullName
 $names='en_us-0','ur_pk-0','pa_in-0','en_us-1','ur_pk-1'
 foreach($name in $names) {
  $src=(Resolve-Path "tests\data\$name.wav").Path
  $original=(Get-FileHash $src).Hash
  $extra=if($name -eq 'ur_pk-1'){'--translate'}else{'--fast'}
  RunChecked $exe "--transcribe `"$src`" --out `"$out`" $extra"
  $body=Get-Content "$out\$name - transcript.txt" -Raw
  if ($body -match 'No speech found|[\u0900-\u097F\u0A00-\u0A7F]' -or ($original -ne (Get-FileHash $src).Hash)) {throw "Invalid result $name"}
 }
 $hashes=(Get-ChildItem $out,tests\data -File | Get-FileHash).Hash
 'test' | Set-Content "$state\options.ini"
 RunChecked $setup $flags
 if ((Get-Content "$state\options.ini") -ne 'test') {throw 'Options lost'}
 RunChecked "$folder\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
 Start-Sleep 3
 foreach($item in @($folder,$state,$reg)) {if(Test-Path -LiteralPath $item){throw "Leftover $item"}}
 if (Compare-Object $hashes (Get-ChildItem $out,tests\data -File | Get-FileHash).Hash) {throw 'User files changed'}
} finally {Remove-NetFirewallRule -DisplayName $rule}
