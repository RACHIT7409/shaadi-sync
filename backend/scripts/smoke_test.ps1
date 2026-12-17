# Baithak smoke test: runs the whole flow against your deployed API.
# Usage (from the backend folder), with an organiser account you created in the web app:
#   powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1 -ApiUrl https://xxxx.execute-api.ap-southeast-2.amazonaws.com -Email you@example.com
# It asks for the password (nothing is stored).
param(
    [Parameter(Mandatory = $true)][string]$ApiUrl,
    [string]$Email = "",
    [ValidateSet(30, 120, 400)][int]$Size = 120
)
$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")

$headers = @{}

function Send-Json($Method, $Uri, $Data) {
    $json = $Data | ConvertTo-Json -Depth 8
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)   # keeps Hindi names intact
    Invoke-RestMethod -Method $Method -Uri $Uri -Body $bytes -Headers $headers -ContentType "application/json; charset=utf-8"
}

function Get-Json($Uri) { Invoke-RestMethod -Uri $Uri -Headers $headers }

Write-Host "1. Health check" -ForegroundColor Cyan
Invoke-RestMethod "$ApiUrl/health" | Format-Table

$config = Invoke-RestMethod "$ApiUrl/config"
if ($config.user_pool_client_id) {
    Write-Host "   Login is on. Signing in..." -ForegroundColor Cyan
    if (-not $Email) { $Email = Read-Host "Organiser email" }
    $secure = Read-Host "Password for $Email" -AsSecureString
    $password = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
    $authBody = @{ AuthFlow = "USER_PASSWORD_AUTH"; ClientId = $config.user_pool_client_id
                   AuthParameters = @{ USERNAME = $Email; PASSWORD = $password } } | ConvertTo-Json -Depth 4
    $auth = Invoke-RestMethod -Method Post -Uri "https://cognito-idp.$($config.region).amazonaws.com/" `
        -Headers @{ "X-Amz-Target" = "AWSCognitoIdentityProviderService.InitiateAuth" } `
        -ContentType "application/x-amz-json-1.1" -Body $authBody
    $headers = @{ Authorization = "Bearer $($auth.AuthenticationResult.IdToken)" }
    Write-Host "   Signed in."
    Write-Host "   Check: the API refuses requests without login..." -NoNewline
    try { Invoke-RestMethod "$ApiUrl/events" | Out-Null; throw "API answered without login!" }
    catch { if ($_.Exception.Response.StatusCode.value__ -eq 401) { Write-Host " yes (401)" } else { throw } }
}

Write-Host "2. Create event with $Size-guest table layout" -ForegroundColor Cyan
$tables = Get-Content (Join-Path $repo "samples\tables_$Size.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$created = Send-Json Post "$ApiUrl/events" @{ name = "Smoke test wedding ($Size guests)"; tables = @($tables) }
$eid = $created.event_id
Write-Host "   event_id = $eid, tables = $($created.tables.Count)"

Write-Host "3. Import guest list" -ForegroundColor Cyan
$csvPath = Join-Path $repo "samples\guests_$Size.csv"
$jsonPath = [System.IO.Path]::GetTempFileName()

try {
    python -c "import json, pathlib, sys; csv=pathlib.Path(sys.argv[1]).read_text(encoding='utf-8-sig'); pathlib.Path(sys.argv[2]).write_text(json.dumps({'csv':csv}, ensure_ascii=False), encoding='utf-8')" "$csvPath" "$jsonPath"

    if ($LASTEXITCODE -ne 0) { throw "JSON creation failed" }

    $result = curl.exe --silent --show-error --fail --connect-timeout 10 --max-time 40 -X POST "$ApiUrl/events/$eid/guests/import" -H "Content-Type: application/json; charset=utf-8" --data-binary "@$jsonPath"

    if ($LASTEXITCODE -ne 0) { throw "Guest import failed" }

    $imported = $result | ConvertFrom-Json
}
finally {
    Remove-Item $jsonPath -ErrorAction SilentlyContinue
}
Write-Host "   guests = $($imported.guests)"

function Wait-SolveJob($JobId) {
    for ($i = 0; $i -lt 45; $i++) {
        Start-Sleep -Seconds 2
        $job = Get-Json "$ApiUrl/events/$eid/jobs/$JobId"
        if ($job.status -ne "running") { return $job }
    }
    throw "Job $JobId still running after 90 seconds"
}

Write-Host "4. Solve" -ForegroundColor Cyan
$start = Send-Json Post "$ApiUrl/events/$eid/solve" @{ mode = "solve" }
$job = Wait-SolveJob $start.job_id
Write-Host "   status = $($job.status), plan version = $($job.result.plan_version)"
$job.result.score | Format-List

Write-Host "5. Late RSVP: a family of 3" -ForegroundColor Cyan
$added = Send-Json Post "$ApiUrl/events/$eid/guests" @{ guests = @(
    @{ name = "Kamla Devi Late"; group = "Late family"; elderly = $true },
    @{ name = "Suresh Late"; group = "Late family" },
    @{ name = "Tinku Late"; group = "Late family" }
) }
Write-Host "   added = $($added.added.Count)"

Write-Host "6. Re-plan" -ForegroundColor Cyan
$start = Send-Json Post "$ApiUrl/events/$eid/solve" @{ mode = "replan" }
$job = Wait-SolveJob $start.job_id
Write-Host "   status = $($job.status), guests moved = $($job.result.moved), plan version = $($job.result.plan_version)"

Write-Host "7. Plan" -ForegroundColor Cyan
$plan = Get-Json "$ApiUrl/events/$eid/plan"
$seated = ($plan.tables | ForEach-Object { $_.guests.Count } | Measure-Object -Sum).Sum
Write-Host "   version = $($plan.version), seated = $seated, unseated = $($plan.unseated.Count), out of date = $($plan.out_of_date)"

Write-Host "8. Guest finds their table" -ForegroundColor Cyan
$found = Invoke-RestMethod "$ApiUrl/find?event_id=$eid&q=kamla"
$found.matches | Format-Table

Write-Host "Smoke test passed. Event id: $eid" -ForegroundColor Green
