#requires -Version 5.1
#requires -RunAsAdministrator
#requires -Modules Hyper-V

<#
.SYNOPSIS
    Reference configuration for CLOUD-OPS and CLOUD-APP startup order.
.DESCRIPTION
    Run on the Hyper-V host, not on the Windows laptop or Ubuntu VMs.
    Read-only unless -Apply is supplied. Does not start, stop or reboot VMs.
    The script packages the Set-VM commands used during the project.
#>
[CmdletBinding()]
param(
    [switch]$Apply,
    [string]$BackupDirectory = 'C:\TDMU-Backup\TV1-Autostart'
)

$ErrorActionPreference = 'Stop'
$Names = @('CLOUD-OPS', 'CLOUD-APP')
$Before = @(Get-VM -Name $Names)
if ($Before.Count -ne 2) { throw 'Expected both project VMs.' }

$Before | Format-Table Name, State, AutomaticStartAction, AutomaticStartDelay, AutomaticStopAction -AutoSize

if (-not $Apply) {
    Write-Host 'Read-only mode. Desired configuration: OPS 30s, APP 120s; Start / ShutDown.'
    return
}

New-Item -ItemType Directory -Path $BackupDirectory -Force | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$Csv = Join-Path $BackupDirectory "VM-Autostart-Before-$Stamp.csv"
$Before | Select-Object Name, AutomaticStartAction, AutomaticStartDelay, AutomaticStopAction |
    Export-Csv -LiteralPath $Csv -NoTypeInformation
Write-Host "Previous settings saved: $Csv"

Set-VM -Name 'CLOUD-OPS' -AutomaticStartAction Start -AutomaticStartDelay 30 -AutomaticStopAction ShutDown
Set-VM -Name 'CLOUD-APP' -AutomaticStartAction Start -AutomaticStartDelay 120 -AutomaticStopAction ShutDown

$After = @(Get-VM -Name $Names)
$After | Format-Table Name, State, AutomaticStartAction, AutomaticStartDelay, AutomaticStopAction -AutoSize
foreach ($VM in $After) {
    $ExpectedDelay = if ($VM.Name -eq 'CLOUD-OPS') { 30 } else { 120 }
    if ([string]$VM.AutomaticStartAction -ne 'Start' -or
        [int]$VM.AutomaticStartDelay -ne $ExpectedDelay -or
        [string]$VM.AutomaticStopAction -ne 'ShutDown') {
        throw "Unexpected startup settings for $($VM.Name). Review the saved CSV."
    }
}
Write-Host 'Startup settings verified. No VM restart was performed.'
