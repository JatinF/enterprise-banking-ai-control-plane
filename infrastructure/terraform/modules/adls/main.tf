variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }

resource "azurerm_storage_account" "lakehouse" {
  name                     = "stbankingai${var.environment}01"
  resource_group_name      = var.resource_group_name
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "GRS"
  account_kind             = "StorageV2"
  is_hns_enabled           = true
  min_tls_version          = "TLS1_2"
}

resource "azurerm_storage_data_lake_gen2_filesystem" "medallion" {
  for_each           = toset(["bronze", "silver", "gold", "quarantine"])
  name               = each.key
  storage_account_id = azurerm_storage_account.lakehouse.id
}

output "storage_account_id" { value = azurerm_storage_account.lakehouse.id }
