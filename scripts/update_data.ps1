# Downloads (first time) or updates (later) the collected data from the GitHub 'data' branch
# into the folder data-branch\ next to the code.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$repo = "https://github.com/rislam21/winter-navigation-ice.git"

if (Test-Path "data-branch\.git") {
    Write-Host "Updating data ..."
    git -C data-branch pull --quiet
} else {
    Write-Host "Downloading data for the first time ..."
    git clone --quiet --branch data --single-branch $repo data-branch
}
$files = (Get-ChildItem "data-branch\data\ais" -Recurse -Filter *.parquet).Count
$days = (Get-ChildItem "data-branch\data\ais" -Directory).Count
Write-Host "Done: $files position files over $days days in data-branch\data" -ForegroundColor Green
