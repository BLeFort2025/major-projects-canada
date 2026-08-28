# PowerShell Runner for Canadian Major Projects Data Update Pipeline
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "🍁 Running Canadian Major Projects Data Update Pipeline..." -ForegroundColor Cyan
Write-Host "Project Directory: $ProjectRoot" -ForegroundColor Gray
Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Cyan

# Execute Python Pipeline
$PythonExe = (Get-Command python).Source
& $PythonExe "$ProjectRoot\scripts\update_projects_pipeline.py"

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✅ Data Pipeline Update Successfully Completed!" -ForegroundColor Green
} else {
    Write-Host "`n❌ Pipeline update failed with exit code $LASTEXITCODE" -ForegroundColor Red
}
