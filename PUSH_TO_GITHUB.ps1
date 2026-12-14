$ErrorActionPreference = 'Stop'
$repo = 'https://github.com/moneyjade7504-cmd/History-Archive-Master.git'
$src = Join-Path $PSScriptRoot 'history-archive-master-v10'
if (!(Test-Path (Join-Path $src 'master.py'))) { throw 'Extract the entire ZIP before running this script.' }
$dest = Join-Path $env:TEMP ('History-Archive-Master-' + [guid]::NewGuid().ToString('N'))
function Run-Git { & git @args; if ($LASTEXITCODE -ne 0) { throw "Git command failed ($LASTEXITCODE): $args" } }
Run-Git clone --branch main -- $repo $dest
Push-Location $dest
try {
    Get-ChildItem -LiteralPath $src -Force | ForEach-Object {
        if ($_.Name -notin @('.git','.env','.venv','__pycache__')) {
            Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse -Force
        }
    }
    Run-Git add --all
    Run-Git status --short
    & git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) { Run-Git commit -m 'Import complete History Archive Master V10' }
    elseif ($LASTEXITCODE -ne 0) { throw 'Could not inspect staged changes.' }
    Run-Git push origin main
    Run-Git log -1 --oneline
    Write-Host "Uploaded project from: $dest"
} finally { Pop-Location }
