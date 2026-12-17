# Baithak smoke test: runs the whole flow against your deployed API.
# Usage (from the backend folder):
#   powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1 -ApiUrl https://xxxx.execute-api.ap-southeast-2.amazonaws.com
param(
    [Parameter(Mandatory = $true)][string]$ApiUrl,
    [ValidateSet(30, 120, 400)][int]$Size = 120
)
$ErrorActionPreference = "Stop"
$ApiUrl = $ApiUrl.TrimEnd("/")
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")

function Send-Json($Method, $Uri, $Data) {
    $json = $Data | ConvertTo-Json -Depth 8
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)   # keeps Hindi names intact
    Invoke-RestMethod -Method $Method -Uri $Uri -Body $bytes -ContentType "application/json; charset=utf-8"
}

Write-Host "1. Health check" -ForegroundColor Cyan
Invoke-RestMethod "$ApiUrl/health" | Format-Table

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
        $job = Invoke-RestMethod "$ApiUrl/events/$eid/jobs/$JobId"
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
$plan = Invoke-RestMethod "$ApiUrl/events/$eid/plan"
$seated = ($plan.tables | ForEach-Object { $_.guests.Count } | Measure-Object -Sum).Sum
Write-Host "   version = $($plan.version), seated = $seated, unseated = $($plan.unseated.Count), out of date = $($plan.out_of_date)"

Write-Host "8. Guest finds their table" -ForegroundColor Cyan
$found = Invoke-RestMethod "$ApiUrl/find?event_id=$eid&q=kamla"
$found.matches | Format-Table

Write-Host "Smoke test passed. Event id: $eid" -ForegroundColor Green
