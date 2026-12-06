param(
    [string]$ResourceGroup = "digibank-tfstate-rg",
    [string]$Location = "eastus2",
    [string]$StorageAccount = "digibanktfstate$(Get-Random -Minimum 10000 -Maximum 99999)",
    [string]$ContainerName = "tfstate"
)

az group create --name $ResourceGroup --location $Location | Out-Null
az storage account create `
    --resource-group $ResourceGroup `
    --name $StorageAccount `
    --sku Standard_LRS `
    --encryption-services blob `
    --min-tls-version TLS1_2 | Out-Null

az storage container create `
    --name $ContainerName `
    --account-name $StorageAccount `
    --auth-mode login | Out-Null

Write-Host "Terraform remote state ready:"
Write-Host "  TFSTATE_RG=$ResourceGroup"
Write-Host "  TFSTATE_STORAGE_ACCOUNT=$StorageAccount"
Write-Host "  TFSTATE_CONTAINER=$ContainerName"
