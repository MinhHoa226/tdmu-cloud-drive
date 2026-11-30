#requires -Version 5.1
#requires -RunAsAdministrator
#requires -Modules Hyper-V
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
# Read-only inventory. Run on the nested Hyper-V host, not on a guest.
# Do not publish raw output if it contains host-specific identifiers.
Get-CimInstance Win32_ComputerSystem |
    Select-Object NumberOfLogicalProcessors, TotalPhysicalMemory
Get-VMSwitch -Name 'Ubuntu-NAT','Cloud-Data' |
    Format-Table Name, SwitchType -AutoSize
Get-NetIPAddress -InterfaceAlias 'vEthernet (Ubuntu-NAT)' -AddressFamily IPv4 |
    Format-Table InterfaceAlias, IPAddress, PrefixLength -AutoSize
Get-NetNat -Name 'UbuntuNAT' |
    Format-Table Name, InternalIPInterfaceAddressPrefix, Active -AutoSize
Get-VM -Name 'CLOUD-APP','CLOUD-OPS' |
    Format-Table Name, State, ProcessorCount, MemoryStartup, AutomaticStartDelay -AutoSize
Get-VMNetworkAdapter -VMName 'CLOUD-APP','CLOUD-OPS' |
    Format-Table VMName, Name, SwitchName -AutoSize
Get-VMHardDiskDrive -VMName 'CLOUD-APP','CLOUD-OPS' | ForEach-Object {
    Get-VHD -Path $_.Path | Select-Object Path, Size, FileSize, VhdType
}
