variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "environment" { type = string }
variable "subnet_id" { type = string }

resource "azurerm_kubernetes_cluster" "aks" {
  name                = "aks-banking-ai-${var.environment}"
  location            = var.location
  resource_group_name = var.resource_group_name
  dns_prefix          = "banking-ai-${var.environment}"

  default_node_pool {
    name           = "system"
    node_count     = 2
    vm_size        = "Standard_D4s_v5"
    vnet_subnet_id = var.subnet_id
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin = "azure"
  }
}

output "cluster_id" { value = azurerm_kubernetes_cluster.aks.id }
