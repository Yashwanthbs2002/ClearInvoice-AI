# Start the API and the dashboard. Press Ctrl+C to stop both.
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$api = Start-Process $python -ArgumentList "-m uvicorn app.api:app --port 8010" -WindowStyle Hidden -PassThru
try {
    & $python -m streamlit run app\dashboard.py
}
finally {
    Stop-Process -Id $api.Id -ErrorAction SilentlyContinue
}
