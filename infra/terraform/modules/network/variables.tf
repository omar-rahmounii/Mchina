variable "name_prefix" {
  description = "Prefix applied to Azure network resource names"
  type        = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "vpc_cidr" {
  description = "CIDR block for the Azure VNet"
  type        = string
  default     = "10.20.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.20.1.0/24"
}

variable "admin_cidr" {
  description = "IPv4 CIDR allowed for SSH (22) and K3s API (6443) — NEVER use 0.0.0.0/0 in production"
  type        = string

  validation {
    condition     = can(cidrhost(var.admin_cidr, 0))
    error_message = "admin_cidr must be a valid IPv4 CIDR (e.g. 203.0.113.10/32)."
  }
}

variable "tags" {
  description = "Common tags applied to all network resources"
  type        = map(string)
  default     = {}
}
