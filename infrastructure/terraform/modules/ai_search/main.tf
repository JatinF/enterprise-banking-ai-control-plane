variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }

resource "azurerm_search_service" "rag" {
  name                          = "srch-banking-ai-${var.environment}"
  resource_group_name           = var.resource_group_name
  location                      = var.location
  sku                           = "standard"
  public_network_access_enabled = false
  semantic_search_sku           = "standard"
}

output "id" { value = azurerm_search_service.rag.id }
