# publish_release.ps1
# Automates publishing a new release of Budget Familial to GitHub.
# Prerequisites: gh CLI installed and authenticated (gh auth login).

param(
    [Parameter(Mandatory=$true)]
    [string]$Version,           # e.g. 1.1.0
    [string]$Repo = "bugetfamilial",
    [string]$Notes = "Nouvelle version de Budget Familial.",
    [string]$InstallerPath = "installer_output\BudgetFamilial_Setup.exe"
)

$ErrorActionPreference = "Stop"

# 1. Check gh auth
$auth = gh auth status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Vous n'etes pas connecte a GitHub. Lancez: gh auth login" -ForegroundColor Red
    exit 1
}

# 2. Ensure repo exists
$repoFull = gh repo view $Repo --json name 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creation du depot $Repo..."
    gh repo create $Repo --public --source=. --remote=origin --push 2>&1 | Out-Null
}

# 3. Update version in updater.py
$updater = "updater.py"
(Get-Content $updater) -replace 'APP_VERSION = "[^"]*"', "APP_VERSION = `"$Version`"" | Set-Content $updater
Write-Host "APP_VERSION mis a jour: $Version"

# 4. Update version.json
$releaseUrl = "https://github.com/$(gh api user --jq .login)/$Repo/releases/download/v$Version/BudgetFamilial_Setup.exe"
$versionJson = @{
    version = $Version
    url = $releaseUrl
    notes = $Notes
} | ConvertTo-Json
$versionJson | Set-Content "version.json"
Write-Host "version.json cree."

# 5. Commit and push version changes
git add updater.py version.json
git commit -m "Release v$Version" 2>&1 | Out-Null
git push 2>&1 | Out-Null

# 6. Create GitHub release with installer
if (-not (Test-Path $InstallerPath)) {
    Write-Host "Installateur introuvable: $InstallerPath" -ForegroundColor Red
    exit 1
}
gh release create "v$Version" $InstallerPath "version.json" --title "Budget Familial v$Version" --notes $Notes --repo $Repo
Write-Host "Release v$Version publiee avec succes!" -ForegroundColor Green
Write-Host "URL de mise a jour: $releaseUrl"