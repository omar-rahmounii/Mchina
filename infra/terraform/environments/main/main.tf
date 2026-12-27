locals {
  common_tags = {
    Project     = "Mchina"
    ManagedBy   = "Terraform"
    Environment = var.environment
  }
}

resource "azurerm_resource_group" "this" {
  name     = "${var.name_prefix}-${var.environment}-rg"
  location = var.azure_region
  tags     = local.common_tags
}

module "network" {
  source = "../../modules/network"

  name_prefix         = var.name_prefix
  resource_group_name = azurerm_resource_group.this.name
  location            = azurerm_resource_group.this.location
  vpc_cidr            = var.vpc_cidr
  public_subnet_cidr  = var.public_subnet_cidr
  admin_cidr          = var.admin_cidr
  tags                = local.common_tags
}

module "compute" {
  source = "../../modules/compute"

  name_prefix               = var.name_prefix
  resource_group_name       = azurerm_resource_group.this.name
  location                  = azurerm_resource_group.this.location
  instance_type             = var.instance_type
  subnet_id                 = module.network.public_subnet_id
  network_security_group_id = module.network.k3s_security_group_id
  admin_username            = var.admin_username
  ssh_public_key            = var.ssh_public_key
  root_volume_size_gb       = var.root_volume_size_gb
  tags                      = local.common_tags
}
