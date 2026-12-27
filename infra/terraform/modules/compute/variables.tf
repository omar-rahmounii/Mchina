variable "name_prefix" {
  description = "Prefix applied to compute resource names"
  type        = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "instance_type" {
  description = "Azure VM size"
  type        = string
  default     = "Standard_B2s"
}

variable "subnet_id" {
  description = "Subnet ID for the VM"
  type        = string
}

variable "network_security_group_id" {
  description = "Network security group ID attached to the VM NIC"
  type        = string
}

variable "admin_username" {
  type    = string
  default = "azureuser"
}

variable "ssh_public_key" {
  description = "SSH public key contents"
  type        = string
}

variable "root_volume_size_gb" {
  description = "OS disk size in GB"
  type        = number
  default     = 30
}

variable "tags" {
  description = "Common tags applied to compute resources"
  type        = map(string)
  default     = {}
}
