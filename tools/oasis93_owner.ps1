# PC-only. Preserve the existing PC50 viewer scope. The status viewer is
# accepted only when the same process runs the bt-status desktop command.
function Test-OasisBtDesktop {
    param($Process,[switch]$SoundOnly)
    if (!$Process -or $Process.HasExited -or $Process.ProcessName -notin 'python','pythonw'){return $false}
    $title=$Process.MainWindowTitle
    if ($SoundOnly -and $Process.ProcessName -ne 'pythonw'){return $false}
    if ($title -like 'OASIS 90*PC50*'){
        return (!$SoundOnly -or $title -like 'OASIS 90*AA * BT * USB *PC50*')
    }
    if ($title -notlike 'OASIS 90*PC52 *' -or
        ($SoundOnly -and $title -notlike 'OASIS 90*AA * BT * USB *PC52 *')){return $false}
    $id93=[int]$Process.Id
    $info=Get-CimInstance Win32_Process -Filter "ProcessId=$id93" -ErrorAction Stop
    return ($info.ProcessId -eq $id93 -and !$Process.HasExited -and
        $info.CommandLine -match '(?:^|[\s"\\/])tools[\\/]oasis90_drive\.py"?\s+"?bt-status"?\s*$')
}
