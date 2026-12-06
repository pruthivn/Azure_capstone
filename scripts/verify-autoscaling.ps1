param(
    [Parameter(Mandatory = $true)]
    [string]$PaymentBaseUrl,
    [int]$DurationSeconds = 90,
    [int]$Concurrency = 6,
    [string]$Namespace = "digital-banking"
)

Write-Host "=== Initial HPA & Pod State ==="
kubectl -n $Namespace get hpa payment-service-hpa
kubectl -n $Namespace get pods -l app=payment-service

Write-Host "`nGenerating synthetic CPU load on $PaymentBaseUrl/simulate/load for $DurationSeconds seconds..."
$stopAt = (Get-Date).AddSeconds($DurationSeconds)
$jobs = @()

for ($w = 1; $w -le $Concurrency; $w++) {
    $jobs += Start-Job -ScriptBlock {
        param($url, $end)
        while ((Get-Date) -lt $end) {
            try {
                Invoke-RestMethod -Method Post -Uri "$url/simulate/load?iterations=200000" -TimeoutSec 10 | Out-Null
            } catch {
                Start-Sleep -Milliseconds 200
            }
        }
    } -ArgumentList $PaymentBaseUrl, $stopAt
}

while ((Get-Date) -lt $stopAt) {
    Write-Host "`n[$(Get-Date -Format 'HH:mm:ss')] HPA & Pods:"
    kubectl -n $Namespace get hpa payment-service-hpa
    kubectl -n $Namespace get pods -l app=payment-service --no-headers | Measure-Object -Line | ForEach-Object { Write-Host "Active payment pods: $($_.Lines)" }
    Start-Sleep -Seconds 10
}

$jobs | Wait-Job | Remove-Job
Write-Host "`nLoad stopped. Watch scale-down with:"
Write-Host "  kubectl -n $Namespace get hpa payment-service-hpa -w"
