variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }

resource "azurerm_cognitive_account" "openai" {
  name                          = "aoai-banking-ai-${var.environment}"
  location                      = var.location
  resource_group_name           = var.resource_group_name
  kind                          = "OpenAI"
  sku_name                      = "S0"
  public_network_access_enabled = false
  custom_subdomain_name         = "aoai-banking-ai-${var.environment}"
}

output "endpoint" { value = azurerm_cognitive_account.openai.endpoint }
output "id" { value = azurerm_cognitive_account.openai.id }
