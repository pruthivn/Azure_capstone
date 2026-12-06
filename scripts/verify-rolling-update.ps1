param(
    [Parameter(Mandatory = $true)]
    [string]$PaymentBaseUrl,
    [Parameter(Mandatory = $true)]
    [string]$NewImage,
    [string]$NewVersion = "v1.1.0",
    [string]$Namespace = "digital-banking"
)

Write-Host "=== Starting Rolling Update to $NewVersion ($NewImage) ==="
$job = Start-Job -ScriptBlock {
    param($url)
    for ($i = 1; $i -le 30; $i++) {
        try {
            $res = Invoke-RestMethod -Uri "$url/version" -TimeoutSec 3
            Write-Output "[$i] 200 OK -> version=$($res.version) pod=$($res.pod)"
        } catch {
            Write-Output "[$i] ERROR -> $($_.Exception.Message)"
        }
        Start-Sleep -Seconds 1
    }
} -ArgumentList $PaymentBaseUrl

kubectl -n $Namespace set image deployment/payment-service payment-service=$NewImage
kubectl -n $Namespace set env deployment/payment-service APP_VERSION=$NewVersion
kubectl -n $Namespace rollout status deployment/payment-service --timeout=180s

Wait-Job $job | Receive-Job
Remove-Job $job

Write-Host "`n=== Updated Pods ==="
kubectl -n $Namespace get pods -l app=payment-service -o wide
