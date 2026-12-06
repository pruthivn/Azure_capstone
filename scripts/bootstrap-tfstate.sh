#!/usr/bin/env bash
set -euo pipefail

RESOURCE_GROUP="${1:-digibank-tfstate-rg}"
LOCATION="${2:-eastus2}"
STORAGE_ACCOUNT="${3:-digibanktfstate$RANDOM}"
CONTAINER_NAME="${4:-tfstate}"

az group create --name "$RESOURCE_GROUP" --location "$LOCATION" >/dev/null
az storage account create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$STORAGE_ACCOUNT" \
  --sku Standard_LRS \
  --encryption-services blob \
  --min-tls-version TLS1_2 >/dev/null

az storage container create \
  --name "$CONTAINER_NAME" \
  --account-name "$STORAGE_ACCOUNT" \
  --auth-mode login >/dev/null

echo "Terraform remote state ready:"
echo "  TFSTATE_RG=$RESOURCE_GROUP"
echo "  TFSTATE_STORAGE_ACCOUNT=$STORAGE_ACCOUNT"
echo "  TFSTATE_CONTAINER=$CONTAINER_NAME"
