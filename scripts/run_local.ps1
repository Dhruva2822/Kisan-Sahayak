# Start AgriSense AI locally (Backend + Frontend)
$ErrorActionPreference = "Stop"

Write-Host "Starting AgriSense AI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backendJob = Start-Process -FilePath ".\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "app.main:app --host 0.0.0.0 --port 8000" `
    -WorkingDirectory ".\backend" `
    -PassThru

Write-Host "Waiting for backend health check..." -ForegroundColor Yellow
$ready = $false
for ($i = 0; $i -lt 25; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
        if ($resp.status -eq "ok") {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 600
    }
}

if (-not $ready) {
    Write-Host "Backend failed to start. Check Python environment and backend logs." -ForegroundColor Red
    if ($backendJob -and -not $backendJob.HasExited) { Stop-Process -Id $backendJob.Id -Force }
    exit 1
}

Write-Host "Backend is ready! Starting Frontend on http://localhost:5173 ..." -ForegroundColor Green
Push-Location ".\frontend"
try {
    npm run dev
} finally {
    Pop-Location
    if ($backendJob -and -not $backendJob.HasExited) {
        Stop-Process -Id $backendJob.Id -Force
    }
}
