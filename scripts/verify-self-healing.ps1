param(
    [Parameter(Mandatory = $true)]
    [string]$PaymentBaseUrl,
    [string]$Namespace = "digital-banking"
)

Write-Host "=== Before Failure: Current Payment Pods ==="
kubectl -n $Namespace get pods -l app=payment-service -o wide

$targetPod = (kubectl -n $Namespace get pods -l app=payment-service -o jsonpath="{.items[0].metadata.name}")
Write-Host "`nTerminating 1 Payment pod ($targetPod) while keeping traffic running..."

$job = Start-Job -ScriptBlock {
    param($url)
    for ($i = 1; $i -le 15; $i++) {
        try {
            $res = Invoke-RestMethod -Uri "$url/version" -TimeoutSec 3
            Write-Output "Request ${i}: 200 OK (pod=$($res.pod), version=$($res.version))"
        } catch {
            Write-Output "Request ${i}: FAILED - $($_.Exception.Message)"
        }
        Start-Sleep -Seconds 1
    }
} -ArgumentList $PaymentBaseUrl

kubectl -n $Namespace delete pod $targetPod --wait=false | Out-Null
Start-Sleep -Seconds 3
Write-Host "`n=== During Recovery ==="
kubectl -n $Namespace get pods -l app=payment-service

Wait-Job $job | Receive-Job
Remove-Job $job

Write-Host "`n=== After Self-Healing ==="
kubectl -n $Namespace rollout status deployment/payment-service --timeout=90s
kubectl -n $Namespace get pods -l app=payment-service -o wide
