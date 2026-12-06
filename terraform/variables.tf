variable "project_name" {
  description = "Short lowercase project prefix used for resource naming."
  type        = string
  default     = "digibank"
}

variable "environment" {
  description = "Deployment environment (dev or prod)."
  type        = string
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be either 'dev' or 'prod'."
  }
}

variable "location" {
  description = "Azure region for all resources."
  type        = string
  default     = "eastus2"
}

variable "vnet_address_space" {
  description = "CIDR block for the Virtual Network."
  type        = list(string)
  default     = ["10.20.0.0/16"]
}

variable "aks_subnet_cidr" {
  description = "CIDR block for the AKS nodes subnet."
  type        = string
  default     = "10.20.1.0/24"
}

variable "services_subnet_cidr" {
  description = "CIDR block for supporting services / private endpoints."
  type        = string
  default     = "10.20.2.0/24"
}

variable "aks_node_vm_size" {
  description = "VM SKU for the AKS system/worker node pool."
  type        = string
  default     = "Standard_D2s_v3"
}

variable "aks_min_nodes" {
  description = "Minimum node count for AKS autoscaler."
  type        = number
  default     = 2
}

variable "aks_max_nodes" {
  description = "Maximum node count for AKS autoscaler."
  type        = number
  default     = 4
}

variable "github_repository" {
  description = "GitHub repository in 'owner/repo' format for OIDC federated identity."
  type        = string
  default     = "YOUR_GITHUB_ORG_OR_USER/Azure_capstone"
}

variable "aks_admin_group_object_ids" {
  description = "Microsoft Entra ID group object IDs granted AKS Cluster Admin."
  type        = list(string)
  default     = []
}
