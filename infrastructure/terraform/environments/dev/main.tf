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
