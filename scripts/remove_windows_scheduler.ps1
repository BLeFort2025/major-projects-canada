# PowerShell Script to Unregister the Automated Windows Scheduled Task
$TaskName = "CanadaMajorProjectsDataSync"

try {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
    Write-Host "✅ Scheduled Task '$TaskName' has been removed." -ForegroundColor Green
} catch {
    Write-Host "Task '$TaskName' not found or already removed." -ForegroundColor Yellow
}
