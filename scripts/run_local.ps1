$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Python313\python.exe"
$logsDir = Join-Path $projectRoot "logs"
$ultraDir = Join-Path $logsDir "ultralytics"

New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
New-Item -ItemType Directory -Force -Path $ultraDir | Out-Null

$env:YOLO_CONFIG_DIR = $ultraDir
$env:API_BASE_URL = "http://127.0.0.1:8000"

Start-Process -FilePath $python `
  -ArgumentList "-c", "import uvicorn; uvicorn.run('app.main:app', host='127.0.0.1', port=8000, log_level='info')" `
  -WorkingDirectory $projectRoot

Start-Process -FilePath $python `
  -ArgumentList "-m", "streamlit", "run", "dashboard/app.py", "--server.port", "8501", "--server.address", "127.0.0.1" `
  -WorkingDirectory $projectRoot

Start-Process -FilePath $python `
  -ArgumentList "-m", "mlflow", "ui", "--host", "127.0.0.1", "--port", "5000" `
  -WorkingDirectory $projectRoot

Write-Host "Backend:   http://127.0.0.1:8000"
Write-Host "Dashboard: http://127.0.0.1:8501"
Write-Host "MLflow:    http://127.0.0.1:5000"
