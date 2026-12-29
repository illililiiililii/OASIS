# PC test only. Use the enrolled USB Samsung as the identity source.
# No pairing, volume-level adjustment, persistent identifiers or automatic playback.
# Repair is manual, or once on a confirmed new stream in the optional guarded desktop.
[CmdletBinding()]
param([switch]$Open,[ValidateRange(10,600)][int]$Seconds=420,[int]$DesktopOwner=0,[switch]$DesktopInput,[switch]$SoundOnly,[switch]$GuardedRepair)
if ($DesktopInput -and (!$DesktopOwner -or ![Console]::IsInputRedirected)){throw 'Desktop pipe required'}
if($GuardedRepair -and !$DesktopInput){throw 'Private desktop receiver required'}
$owner=$null
if($SoundOnly){
    if($Open -or $DesktopOwner -or $DesktopInput){throw 'Existing BT desktop only'}
    $owners=@(Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object {
        $_.MainWindowTitle -like 'OASIS 90*AA * BT * USB *PC50*'
    })
    if($owners.Count -ne 1){throw 'One running BT music desktop required'}
    $owner=$owners[0]
}
if($DesktopOwner){
    $owner=Get-Process -Id $DesktopOwner -ErrorAction Stop
    if(!$Open -or $owner.ProcessName -notin @('python','pythonw') -or
       $owner.MainWindowTitle -notlike 'OASIS 90*PC50*'){throw 'OASIS desktop required'}
}
$ErrorActionPreference='Stop'
. "$PSScriptRoot\oasis60_audio_sources.ps1" | Out-Null
$kit=Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'Workspace\work\renew-26-rear-nav-check\android-usb-tools'
$pins=@{
    'adb.exe'='bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee'
    'AdbWinApi.dll'='ed20abfb8b423029a2278d3947c1a1235774afd1b0e0e08405591e6f1d237a49'
    'AdbWinUsbApi.dll'='ac658211ac7991ce581f4f2efff86358abdca8eb1bc0f38d7686cbf4215f7c1f'
}
foreach($file in $pins.Keys){
    if((Get-FileHash -LiteralPath (Join-Path $kit $file)).Hash -ne $pins[$file]){throw 'Unverified kit'}
}
if(Get-NetTCPConnection -LocalPort 5056 -State Listen -ErrorAction SilentlyContinue){throw 'Busy'}
$adb=Join-Path $kit 'adb.exe'
& $adb -P 5056 start-server
if($LASTEXITCODE){throw 'ADB unavailable'}
try {
    Start-Sleep -Seconds 2
    $maker=& $adb -P 5056 -d shell getprop ro.product.manufacturer
    if($LASTEXITCODE -or $maker -ne 'samsung'){throw 'Single authorized Samsung required'}
    $local=@(& $adb -P 5056 -d shell dumpsys bluetooth_manager |
        Select-String '^\s*address:\s*((?:[0-9a-f]{2}:){5}[0-9a-f]{2})\s*$')
    if($LASTEXITCODE -or $local.Count -ne 1){throw 'No unique address'}
    $peer=$local[0].Matches[0].Groups[1].Value.Replace(':','')
} finally {
    & $adb -P 5056 kill-server
}
if($peer -in @('020000000000','000000000000','FFFFFFFFFFFF')){throw 'No usable address'}
$devices=@($peers | Where-Object {$_.Id.Replace(':','').EndsWith($peer,[StringComparison]::OrdinalIgnoreCase)})
$targets=@($found | Where-Object {$_.IsEnabled -and $_.Id -match "&$($peer)_[0-9A-F]+#.*\\SNK$"})
Write-Output "classic $($peers.Count) sinks $($found.Count) matches $($devices.Count) / $($targets.Count)"
if($devices.Count -ne 1 -or $targets.Count -ne 1){throw 'No unique paired USB phone/A2DP match'}
Write-Output 'paired USB phone matched'
if($SoundOnly -or $DesktopInput){
    . "$PSScriptRoot\oasis92_sink.ps1"
    $sinkName=$targets[0].Name
    $uniqueName=@($found | Where-Object {$_.IsEnabled -and $_.Name -eq $sinkName}).Count -eq 1
    if($SoundOnly){
        if(!$uniqueName -or $owner.HasExited){throw 'Existing unique BT owner required'}
        Invoke-OasisSinkRefresh $sinkName
        return
    }
}
if(!$Open){return}
$stop=[DateTime]::UtcNow.AddSeconds($Seconds)
if($DesktopInput){
    # One byte per manual request on a private viewer pipe. No device
    # name from the viewer and no USB enumeration during projection.
    $stream=[Console]::OpenStandardInput()
    $command=New-Object byte[] 1
}
do {
    $again=$false
    $counters=@()
    if($owner -and $owner.HasExited){break}
    $session=[Windows.Media.Audio.AudioPlaybackConnection]::TryCreateFromId($targets[0].Id)
    if(!$session){throw 'No receiver'}
    try {
        $session.Start()
        $result=Wait-OasisAudioEnumeration ($session.OpenAsync()) ([Windows.Media.Audio.AudioPlaybackConnectionOpenResult,Windows.Media.Audio,ContentType=WindowsRuntime])
        Write-Output "open $($result.Status) state $($session.State)"
        if([string]$result.Status -ne 'Success' -and !$DesktopInput){throw 'Open failed'}
        if($DesktopInput){
            $read=$stream.ReadAsync($command,0,1)
            Write-Output 'receiver manual'
        }
        $lastState=''
        $wasOpen=$false
        $attempted=$false
        while(($owner -and !$owner.HasExited) -or (!$owner -and [DateTime]::UtcNow -lt $stop)){
            if($DesktopInput -and $read.IsCompleted){
                if($read.Result -eq 1 -and $command[0] -eq 83){
                    foreach($counter in $counters){$counter.Dispose()}
                    $counters=@()
                    $result='unmatched'
                    if($uniqueName -and [string]$session.State -eq 'Opened' -and !$owner.HasExited){
                        try {$result=Invoke-OasisSinkRefresh $sinkName}
                        catch {$result='unavailable'}
                    }
                    Write-Output "repair $result"
                    $read=$stream.ReadAsync($command,0,1)
                    Write-Output 'receiver manual'
                    continue
                }
                if($read.Result -eq 1 -and $command[0] -eq 67){
                    # C is a manual reconnect from the closed state only.
                    $decision=Invoke-OasisClosedReceiver $session $owner $wasOpen $attempted {
                        param($existing)
                        $answer=Wait-OasisAudioEnumeration ($existing.OpenAsync()) ([Windows.Media.Audio.AudioPlaybackConnectionOpenResult,Windows.Media.Audio,ContentType=WindowsRuntime])
                        return [string]$answer.Status
                    }
                    if($decision -ceq 'stop'){break}
                    if($decision -ceq 'recreate' -and [string]$session.State -ceq 'Closed'){
                        $again=$true
                        break
                    }
                    if($decision -cin @('Success','RequestTimedOut','DeniedBySystem','UnknownFailure')){
                        $attempted=$true
                        Write-Output "open $decision state $($session.State)"
                    }
                    $read=$stream.ReadAsync($command,0,1)
                    Write-Output 'receiver manual'
                    continue
                }
                $again=($read.Result -eq 1 -and $command[0] -eq 82)
                break
            }
            $state=[string]$session.State
            if($state -ne $lastState){
                Write-Output "receiver $state $([DateTime]::UtcNow.ToString('o'))"
                $lastState=$state
                if($state -ceq 'Opened'){
                    $wasOpen=$true
                    $attempted=$false
                }
                foreach($counter in $counters){$counter.Dispose()}
                $counters=@()
                if($GuardedRepair -and $uniqueName -and $state -eq 'Opened'){
                    try {$counters=@(Open-OasisRadioCounters)} catch {$counters=@()}
                }
            } elseif($counters.Count -eq 4){
                if(Test-OasisRadioStream $counters){
                    # Once per opening. A new command, a closed desktop or a
                    # stopped stream during the meter window cancels repair.
                    Write-Output 'repair checking'
                    try {
                        $outcome=Invoke-OasisSinkRefresh $sinkName {
                            !$owner.HasExited -and !$read.IsCompleted -and
                                [string]$session.State -eq 'Opened' -and (Test-OasisRadioStream $counters)
                        } -OverlapRadio
                    } catch {$outcome='unavailable'}
                    if ($outcome -eq 'interrupted') {
                        # No permission sent. A transient first burst should
                        # not use up the one attempt for this receiver.
                        Write-Output 'repair cancelled'
                        Start-Sleep -Seconds 1
                        continue
                    }
                    foreach($counter in $counters){$counter.Dispose()}
                    $counters=@()
                    Write-Output "repair $outcome"
                }
            }
            # Keep the one-second radio sample interval but wake on a button.
            if($DesktopInput){$null=$read.Wait(1000)}else{Start-Sleep -Seconds 1}
        }
    } finally {
        foreach($counter in $counters){$counter.Dispose()}
        $session.Dispose()
        Write-Output 'receiver released'
    }
    if($again){Start-Sleep -Seconds 2}
} while($again)
