# Optional: restore Baithak's six bundled photos if they are missing.
# They already ship with the Step 8b update, so this is normally unnecessary.
$ErrorActionPreference = "Stop"
$dir = Join-Path $PSScriptRoot "..\public\images"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$photos = [ordered]@{
  "wedding-hero.jpg"    = 9703892
  "wedding-login.jpg"   = 33914522
  "wedding-seating.jpg" = 3376769
  "wedding-guests.jpg"  = 32428340
  "table-setup.jpg"     = 16120234
  "wedding-welcome.jpg" = 33508474
}
foreach ($name in $photos.Keys) {
  $id = $photos[$name]
  $out = Join-Path $dir $name
  $url = "https://images.pexels.com/photos/$id/pexels-photo-$id.jpeg?auto=compress&cs=tinysrgb&w=1400"
  $tmp = "$out.download"
  Write-Host "Downloading $name..."
  try {
    Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing
    Move-Item -LiteralPath $tmp -Destination $out -Force
    Write-Host ("  {0:N0} KB" -f ((Get-Item $out).Length / 1KB))
  } finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
  }
}
Write-Host "Done. Photos saved in public\images" -ForegroundColor Green
