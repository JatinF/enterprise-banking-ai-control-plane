variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }
variable "tenant_id" { type = string }

resource "azurerm_key_vault" "main" {
  name                       = "kv-banking-ai-${var.environment}"
  location                   = var.location
  resource_group_name        = var.resource_group_name
  tenant_id                  = var.tenant_id
  sku_name                   = "standard"
  enable_rbac_authorization  = true
  purge_protection_enabled   = true
  soft_delete_retention_days = 90
}

output "vault_uri" { value = azurerm_key_vault.main.vault_uri }
