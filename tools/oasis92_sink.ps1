function Invoke-OasisSinkRefresh([string]$Name) {
    if(!$Name -or $Name.Length -gt 255){return 'unmatched'}
    $info=New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName=Join-Path $env:LOCALAPPDATA 'i30-phase2-venv\Scripts\python.exe'
    $info.Arguments='-B -s "'+(Join-Path $PSScriptRoot 'oasis92_sink.py')+'" --matched-sink'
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
        $process.StandardInput.Close()
        $errorRead=$process.StandardError.ReadToEndAsync()
        $outputRead=$process.StandardOutput.ReadToEndAsync()
        $process.WaitForExit()
        $result=$outputRead.Result.Trim()
        if(!$process.ExitCode -and $result -cmatch '^(quiet|signal|protected|changed|unmatched|recovered|restore-error)$'){
            return $result
        }
        return 'unavailable'
    } finally {
        $process.Dispose()
    }
}
