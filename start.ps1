# Start the API and the dashboard. Press Ctrl+C to stop both.
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# An old copy of this app can still hold a port, for example after its window was closed.
foreach ($port in 8010, 8510) {
    $owners = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($owner in $owners) {
        $command = (Get-CimInstance Win32_Process -Filter "ProcessId=$owner").CommandLine
        if ($command -match "app\.api:app|streamlit_app\.py|app\\dashboard\.py") {
            Write-Host "Closing the old app on port $port."
            Stop-Process -Id $owner -Force
            Start-Sleep -Seconds 1
        }
        else {
            Write-Host "STOPPED: another program uses port $port. Close it, then start again."
            exit 1
        }
    }
}

Write-Host "Starting. This window stays busy while the app runs. Press Ctrl+C to stop."
$api = Start-Process $python -ArgumentList "-m uvicorn app.api:app --port 8010" -WindowStyle Hidden -PassThru
try {
    # LOCAL_ONLY means no password page. It is safe here, because only this computer can open the address.
    $env:LOCAL_ONLY = "yes"
    & $python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8510
}
finally {
    Stop-Process -Id $api.Id -ErrorAction SilentlyContinue
}
