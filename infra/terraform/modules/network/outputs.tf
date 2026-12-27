output "vpc_id" {
  description = "ID of the created VNet"
  value       = azurerm_virtual_network.this.id
}

output "public_subnet_id" {
  description = "ID of the public subnet"
  value       = azurerm_subnet.public.id
}

output "k3s_security_group_id" {
  description = "ID of the K3s network security group"
  value       = azurerm_network_security_group.k3s.id
}
