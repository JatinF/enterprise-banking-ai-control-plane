terraform {
  required_version = ">= 1.7.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
}

data "azurerm_client_config" "current" {}

variable "environment" {
  type    = string
  default = "dev"
}

variable "location" {
  type    = string
  default = "eastus2"
}

resource "azurerm_resource_group" "platform" {
  name     = "rg-banking-ai-${var.environment}"
  location = var.location
  tags = {
    project        = "enterprise-banking-ai-control-plane"
    environment    = var.environment
    classification = "synthetic-only"
  }
}

module "networking" {
  source              = "../../modules/networking"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
}

module "aks" {
  source              = "../../modules/aks"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
  subnet_id           = module.networking.aks_subnet_id
}

module "azure_openai" {
  source              = "../../modules/azure_openai"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
}

module "ai_search" {
  source              = "../../modules/ai_search"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
}

module "adls" {
  source              = "../../modules/adls"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
}

module "key_vault" {
  source              = "../../modules/key_vault"
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  environment         = var.environment
  tenant_id           = data.azurerm_client_config.current.tenant_id
}
