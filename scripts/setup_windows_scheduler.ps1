<#
.SYNOPSIS
    Registers a recurring automated background task in Windows Task Scheduler to update the Major Projects dataset.
.DESCRIPTION
    Creates a Windows Scheduled Task that automatically executes the data update pipeline on your laptop.
.PARAMETER Frequency
    The frequency of the update: 'Daily' or 'Weekly' (Default: 'Weekly').
.PARAMETER Time
    The time of day to run the update (Default: '09:00AM').
.PARAMETER DayOfWeek
    The day of the week if running weekly (Default: 'Monday').
#>

param (
    [ValidateSet("Daily", "Weekly")]
    [string]$Frequency = "Weekly",

    [string]$Time = "09:00AM",

    [ValidateSet("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")]
    [string]$DayOfWeek = "Monday"
)

$TaskName = "CanadaMajorProjectsDataSync"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$RunnerScript = "$ProjectRoot\scripts\run_update.ps1"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "🍁 Configuring Windows Scheduled Task for Data Updates..." -ForegroundColor Cyan
Write-Host "Task Name: $TaskName" -ForegroundColor Gray
Write-Host "Frequency: $Frequency at $Time (Day: $DayOfWeek)" -ForegroundColor Gray
Write-Host "Script:    $RunnerScript" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Cyan

# Define Action
$Action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$RunnerScript`"" `
    -WorkingDirectory "$ProjectRoot"

# Define Trigger
if ($Frequency -eq "Daily") {
    $Trigger = New-ScheduledTaskTrigger -Daily -At $Time
} else {
    $Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $DayOfWeek -At $Time
}

# Define Settings (Laptop power-friendly, wake computer if supported)
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

# Register the Scheduled Task
try {
    # Unregister if previously existing
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Description "Automated weekly sync of Canada Major Projects and IAAC Regulatory Review data." | Out-Null

    Write-Host "`n✅ SUCCESS! Windows Scheduled Task '$TaskName' has been successfully registered!" -ForegroundColor Green
    Write-Host "Your laptop will now automatically run the update pipeline every $DayOfWeek at $Time in the background." -ForegroundColor White
    Write-Host "You can inspect the execution logs anytime at: $ProjectRoot\logs\update_pipeline.log" -ForegroundColor Cyan
} catch {
    Write-Host "`n❌ Error registering scheduled task: $_" -ForegroundColor Red
    Write-Host "Tip: If permission is denied, please run PowerShell as Administrator." -ForegroundColor Yellow
}
