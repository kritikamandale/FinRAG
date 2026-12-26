$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$web = Join-Path $root 'frontend'
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path "$web\.next\BUILD_ID")) { throw 'Build the frontend with npm run build first.' }
foreach ($port in 8000,3000) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port already in use."
    }
}
if (!(Test-Path "$root\data\accounts\*.json")) {
    Write-Output "FinRAG requires a private account. Choose a username and keep the generated key safe."
    $username = Read-Host "Username"
    & $python -m finrag.access $username
    if ($LASTEXITCODE -ne 0) { throw "Account setup did not complete." }
}
$api = Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList '-m','uvicorn','finrag.api:app','--host','127.0.0.1','--port','8000','--no-access-log','--no-proxy-headers' -RedirectStandardError "$root\data\api.log" -WindowStyle Hidden -PassThru
$ui = Start-Process -FilePath 'node.exe' -WorkingDirectory $web -ArgumentList 'node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','3000' -RedirectStandardError "$root\data\frontend.log" -WindowStyle Hidden -PassThru
Write-Output "FinRAG at http://127.0.0.1:3000. API PID $($api.Id), UI PID $($ui.Id)"
