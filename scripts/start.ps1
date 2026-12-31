$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8000 already in use.'
}
if (!(Test-Path "$root\data\accounts\*.json")) {
    Write-Output "FinRAG requires a private account. Choose a username and keep the generated key safe."
    $username = Read-Host "Username"
    & $python -m finrag.access $username
    if ($LASTEXITCODE -ne 0) { throw "Account setup did not complete." }
}
$api = Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList '-m','uvicorn','finrag.api:app','--host','127.0.0.1','--port','8000','--no-access-log','--no-proxy-headers' -RedirectStandardError "$root\data\api.log" -WindowStyle Hidden -PassThru
Write-Output "FinRAG API at http://127.0.0.1:8000/docs. PID $($api.Id)"
