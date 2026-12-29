function Open-OasisRadioCounters {
    $radio=[Diagnostics.PerformanceCounterCategory]::new('Bluetooth Radio')
    $names=@($radio.GetInstanceNames())
    if($names.Count -ne 1){return}
    $items=@()
    try {
        foreach($key in @('Classic ACL bytes read/sec','A2dp Offload Connections','Classic ACL Connections','ACL flush events/sec')){
            $item=[Diagnostics.PerformanceCounter]::new('Bluetooth Radio',$key,$names[0],$true)
            $items+=$item
            $null=$item.NextValue()
        }
        return $items
    } catch {
        foreach($item in $items){$item.Dispose()}
        return
    }
}

function Test-OasisRadioStream($Counters) {
    if(!$Counters -or $Counters.Count -ne 4){return $false}
    try {
        $values=@(foreach($item in $Counters){$item.NextValue()})
        # High classic traffic is a trigger only. A unique matching sink,
        # silence and the original owner's confirmation are also required.
        return ($values.Count -eq 4 -and $values[0] -ge 12000 -and $values[0] -le 100000 -and
            $values[1] -eq 0 -and $values[2] -eq 1 -and $values[3] -eq 0)
    } catch {return $false}
}

function Test-OasisRadioConfirmation([scriptblock]$ConfirmStream) {
    # Reject missing, ambiguous or non-boolean results. A private owner
    # callback checks the pending command and receiver on each sample.
    try {
        $evidence=@(& $ConfirmStream)
        return ($evidence.Count -eq 1 -and $evidence[0] -is [bool] -and $evidence[0])
    } catch {return $false}
}

function Wait-OasisRadioWindow([scriptblock]$ConfirmStream) {
    # The caller already saw one full busy sample. Continue observing while
    # Python starts and meters the same Windows session. No permission yet.
    for ($interval=0; $interval -lt 2; $interval++) {
        Start-Sleep -Milliseconds 1000
        if (!(Test-OasisRadioConfirmation $ConfirmStream)) { return $false }
    }
    return $true
}

function Invoke-OasisSinkRefresh([string]$Name,[scriptblock]$ConfirmStream=$null,[switch]$OverlapRadio) {
    if ($OverlapRadio -and !$ConfirmStream) {return 'cancelled'}
    if(!$Name -or $Name.Length -gt 255 -or $Name -match '[\x00-\x1f]'){return 'unmatched'}
    $info=New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName=Join-Path $env:LOCALAPPDATA 'i30-phase2-venv\Scripts\python.exe'
    $info.Arguments='-B -s "'+(Join-Path $PSScriptRoot 'oasis92_sink.py')+'" --matched-sink'
    if($ConfirmStream){$info.Arguments=$info.Arguments.Replace('--matched-sink','--active-stream')}
    $info.CreateNoWindow=$true
    $info.UseShellExecute=$false
    $info.RedirectStandardInput=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $info.EnvironmentVariables['PYTHONPATH']=Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'Workspace\astra72\monitor'
    $process=[Diagnostics.Process]::Start($info)
    try {
        $bytes=[Text.Encoding]::UTF8.GetBytes($Name)
        $process.StandardInput.BaseStream.Write($bytes,0,$bytes.Length)
        $errorRead=$process.StandardError.ReadToEndAsync()
        $result=$null
        if($ConfirmStream){
            $process.StandardInput.BaseStream.WriteByte(10)
            $process.StandardInput.BaseStream.Flush()
            $line=$process.StandardOutput.ReadLineAsync()
            if ($OverlapRadio) {
                if (!(Wait-OasisRadioWindow $ConfirmStream)) {
                    $process.StandardInput.Close()
                    return 'interrupted'
                }
                $lastBusy=[Diagnostics.Stopwatch]::StartNew()
            }
            if(!$line.Wait(16000)){$process.StandardInput.Close();return 'unavailable'}
            if($line.Result -ceq 'check'){
                if ($OverlapRadio) {
                    $left=1000-$lastBusy.ElapsedMilliseconds
                    if ($left -gt 0) {Start-Sleep -Milliseconds $left}
                }
                if (Test-OasisRadioConfirmation $ConfirmStream){
                    $process.StandardInput.BaseStream.WriteByte(80)
                    $process.StandardInput.BaseStream.WriteByte(10)
                    $process.StandardInput.BaseStream.Flush()
                }
            } else {
                $result=$line.Result
            }
        }
        $process.StandardInput.Close()
        $outputRead=$process.StandardOutput.ReadToEndAsync()
        $process.WaitForExit()
        if(!$result){$result=$outputRead.Result.Trim()}
        if(!$process.ExitCode -and $result -cmatch '^(quiet|signal|protected|changed|unmatched|recovered|restore-error|cancelled)$'){
            return $result
        }
        return 'unavailable'
    } finally {
        try {$process.StandardInput.Close()} catch {}
        $process.Dispose()
    }
}

# The desktop requested a reconnect while it displayed a closed receiver.
# Keep the same matched WinRT session on the first attempt after loss.
# Do not interrupt a connection which reopened between the click and receipt.
function Invoke-OasisClosedReceiver {
    param($Session, $Owner, [bool]$WasOpen, [bool]$Attempted, [scriptblock]$OpenExisting)
    if (!$Session -or !$Owner -or $Owner.HasExited) {return 'stop'}
    $state=[string]$Session.State
    if ($state -ceq 'Opened') {return 'keep'}
    if ($state -cne 'Closed') {return 'unknown'}
    if (!$WasOpen -or $Attempted) {return 'recreate'}
    if ($Owner.HasExited) {return 'stop'}
    try {
        $answer=@(& $OpenExisting $Session)
        if ($answer.Count -eq 1 -and $answer[0] -is [string] -and
            $answer[0] -cin @('Success','RequestTimedOut','DeniedBySystem','UnknownFailure')) {
            return $answer[0]
        }
    } catch {
        # Never forward the adapter name or the free-form Windows error.
    }
    return 'UnknownFailure'
}
