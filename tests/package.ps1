$ErrorActionPreference='Stop'
$version=(Get-Content version.txt -Raw).Trim()
$setup=(Resolve-Path "release\VoiceNoteTranscriber-Setup-$version.exe").Path
$folder="$env:LOCALAPPDATA\Programs\Voice Note Transcriber"
$exe="$folder\VoiceNoteTranscriber.exe"
$state="$env:LOCALAPPDATA\VoiceNoteTranscriber"
$reg='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{F8A78E6C-49D1-4E40-BE3F-6E3E33DF5157}_is1'
function RunChecked($program,$parameters) {
 Write-Host "Starting $program $parameters"
 $timer=[Diagnostics.Stopwatch]::StartNew()
 $job=Start-Process -FilePath $program -ArgumentList $parameters -PassThru
 while (-not $job.WaitForExit(15000)) {
  $job.Refresh()
  Write-Host "Still running $program after $($timer.Elapsed). CPU $($job.CPU), RSS $($job.WorkingSet64)"
  if ($job.MainWindowTitle -or $timer.Elapsed.TotalMinutes -ge 8) {
   Write-Host "Window title $($job.MainWindowTitle)"
   if ($program -eq $exe) {
    Add-Type -AssemblyName UIAutomationClient
    Add-Type -AssemblyName UIAutomationTypes
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($job.MainWindowHandle)
    if ($root) {
     $nodes=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
     foreach($node in $nodes) { Write-Host $node.Current.Name }
    }
   }
   if ($timer.Elapsed.TotalMinutes -ge 8 -or $program -eq $exe) {
    $job.Kill($true)
    throw "Unexpected dialog or timeout during $program"
   }
  }
 }
 if ($job.ExitCode -ne 0) {
  if (Test-Path "$state\errors.log") { Get-Content "$state\errors.log" -Tail 4 }
  if (Test-Path "$env:RUNNER_TEMP\setup.log") { Get-Content "$env:RUNNER_TEMP\setup.log" -Tail 12 }
  throw "$program failed $($job.ExitCode)"
 }
 Write-Host "Completed $program in $($timer.Elapsed)"
}
if ((Test-Path $folder) -or (Test-Path $state)) {throw 'Use a clean disposable runner'}
$flags='/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER'
RunChecked $setup "$flags /LOG=`"$env:RUNNER_TEMP\setup.log`""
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
 RunChecked $setup "$flags /LOG=`"$env:RUNNER_TEMP\setup.log`""
 if ((Get-Content "$state\options.ini") -ne 'test') {throw 'Options lost'}
 RunChecked "$folder\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
 Start-Sleep 3
 foreach($item in @($folder,$state,$reg)) {if(Test-Path -LiteralPath $item){throw "Leftover $item"}}
 if (Compare-Object $hashes (Get-ChildItem $out,tests\data -File | Get-FileHash).Hash) {throw 'User files changed'}
} finally {Remove-NetFirewallRule -DisplayName $rule}
