output "vpc_id" {
  description = "VNet ID"
  value       = module.network.vpc_id
}

output "security_group_id" {
  description = "K3s host network security group ID"
  value       = module.network.k3s_security_group_id
}

output "instance_id" {
  description = "Azure VM resource ID"
  value       = module.compute.instance_id
}

output "public_ip" {
  description = "Static public IP of the K3s VM (use in Ansible inventory and DNS)"
  value       = module.compute.public_ip
}

output "ssh_command" {
  description = "Convenience SSH command template"
  value       = "ssh -i ~/.ssh/mchina-azure ${var.admin_username}@${module.compute.public_ip}"
}
