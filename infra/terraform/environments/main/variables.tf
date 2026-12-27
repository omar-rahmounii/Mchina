variable "subscription_id" {
  description = "Azure subscription ID used for Mchina"
  type        = string
}

variable "azure_region" {
  description = "Azure region to deploy Mchina infrastructure"
  type        = string
  default     = "West Europe"
}

variable "environment" {
  description = "Environment label for tagging"
  type        = string
  default     = "cluster"
}

variable "name_prefix" {
  description = "Naming prefix for Azure resources"
  type        = string
  default     = "mchina"
}

variable "vpc_cidr" {
  description = "Azure VNet CIDR block"
  type        = string
  default     = "10.20.0.0/16"
}

variable "public_subnet_cidr" {
  description = "Public subnet CIDR block"
  type        = string
  default     = "10.20.1.0/24"
}

variable "admin_cidr" {
  description = "Your public IPv4 CIDR allowed for SSH (22) and K3s API (6443), e.g. 203.0.113.10/32"
  type        = string
}

variable "instance_type" {
  description = "Azure VM size (Standard_B2s is the recommended budget option)"
  type        = string
  default     = "Standard_B2s"
}

variable "admin_username" {
  description = "Admin username for the Azure Linux VM"
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key" {
  description = "Contents of the SSH public key used to access the VM"
  type        = string
}

variable "root_volume_size_gb" {
  description = "Encrypted OS disk size in GB"
  type        = number
  default     = 64
}
