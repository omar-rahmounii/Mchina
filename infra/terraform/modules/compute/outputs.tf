output "instance_id" {
  description = "Azure VM resource ID"
  value       = azurerm_linux_virtual_machine.k3s.id
}

output "public_ip" {
  description = "Static public IP attached to the K3s node"
  value       = azurerm_public_ip.k3s.ip_address
}

output "private_ip" {
  description = "Private VNet IP of the K3s node"
  value       = azurerm_network_interface.k3s.private_ip_address
}
