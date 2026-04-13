$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Path
$VENV = "$ROOT\.venv\Scripts"

function Start-Service($title, $command) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command",
        "`$host.UI.RawUI.WindowTitle = '$title'; $command"
}

Write-Host ""
Write-Host "  Starting Job Alert services..." -ForegroundColor Cyan
Write-Host ""

Start-Service "FastAPI Backend" "cd '$ROOT\api'; & '$VENV\uvicorn.exe' main:app --port 8000"
Write-Host "  [1/3] FastAPI backend       -> http://localhost:8000/docs" -ForegroundColor Green

Start-Service "React Frontend" "cd '$ROOT\frontend'; npm run dev"
Write-Host "  [2/3] React frontend        -> http://localhost:5173" -ForegroundColor Green

Start-Service "Job Alert Scraper" "cd '$ROOT'; & '$VENV\python.exe' -m job_alert"
Write-Host "  [3/3] Job alert scraper     -> writing to PostgreSQL" -ForegroundColor Green

Write-Host ""
Write-Host "  All services started. Each runs in its own window." -ForegroundColor Cyan
Write-Host ""
