# Run PowerShell as Administrator. Replace the subnet with your VMware Host-only CIDR.
param(
    [Parameter(Mandatory=$true)][string]$HostOnlySubnet,
    [Parameter(Mandatory=$true)][string]$PortalHostOnlyIP
)
$parts = $HostOnlySubnet.Split('/')
if ($parts.Count -ne 2) { throw "Subnet must use CIDR notation, such as 192.168.88.0/24." }
$network = [System.Net.IPAddress]::Parse($parts[0]).GetAddressBytes()
$portal = [System.Net.IPAddress]::Parse($PortalHostOnlyIP).GetAddressBytes()
$prefix = [int]$parts[1]
if ($network.Count -ne 4 -or $portal.Count -ne 4 -or $prefix -lt 0 -or $prefix -gt 32) { throw "Use valid IPv4 values and a prefix from 0 to 32." }
$remaining = $prefix
for ($i = 0; $i -lt 4; $i++) {
    $bits = [Math]::Min(8, [Math]::Max(0, $remaining))
    $mask = if ($bits -eq 0) { 0 } else { (255 -shl (8 - $bits)) -band 255 }
    if (($network[$i] -band $mask) -ne ($portal[$i] -band $mask)) { throw "Portal IP must belong to the Host-only subnet." }
    $remaining -= $bits
}
Get-NetFirewallRule -DisplayName "Honey Pot Intelligence Demo 8080" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "Honey Pot Intelligence Demo 8080" -Direction Inbound -Action Allow `
    -Protocol TCP -LocalPort 8080 -LocalAddress $PortalHostOnlyIP -RemoteAddress $HostOnlySubnet `
    -Profile Private -Description "Contained Honey Pot Intelligence presentation demo"
Write-Host "Created a private-profile rule limited to $HostOnlySubnet -> $PortalHostOnlyIP`:8080"
