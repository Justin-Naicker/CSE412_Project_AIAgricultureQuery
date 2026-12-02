<#
  Windows tests for AI Agriculture Query. Run from the repository root:

    .\docs\windows_tests\run_windows_tests.ps1             # all tests (about 15 paid model calls)
    .\docs\windows_tests\run_windows_tests.ps1 -SkipLLM    # free: no model calls
    .\docs\windows_tests\run_windows_tests.ps1 -FullSetup  # also build the optional agriculture_app database
    .\docs\windows_tests\run_windows_tests.ps1 -Evaluate   # also run the project's 20 reference questions

  Needs the normal setup first (uv sync, setup_engine.py, restored database, .env).
  Asks for the postgres password (or reads $env:WT_ADMIN_PASSWORD). Nothing secret is saved.
  Results go to docs\windows_tests\results\.
#>
param([switch]$SkipLLM, [switch]$FullSetup, [switch]$Evaluate)

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$Results = Join-Path $PSScriptRoot 'results'
New-Item -ItemType Directory -Force $Results | Out-Null
Set-Location $Root
$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
$Uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $Uv) { $Uv = "$env:USERPROFILE\.local\bin\uv.exe" }

if (-not $env:WT_ADMIN_PASSWORD) {
    $s = Read-Host 'postgres password' -AsSecureString
    $env:WT_ADMIN_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
}

# Optional: build agriculture_app (Global + Satellite collections), as in docs/DATABASE_UPGRADE.md
if ($FullSetup) {
    $env:PGPASSWORD = $env:WT_ADMIN_PASSWORD
    & {
        & "$PgBin\createdb.exe" -h 127.0.0.1 -U postgres agriculture_app
        & "$PgBin\pg_restore.exe" -h 127.0.0.1 -U postgres --no-owner --no-privileges --exit-on-error --single-transaction -d agriculture_app database\agriculture_db.dump
        $env:CODEX_DB_ADMIN_DSN = "host=127.0.0.1 port=5432 dbname=agriculture_app user=postgres password=$($env:WT_ADMIN_PASSWORD)"
        & $Uv run python scripts/build_geography.py --check-only
        & $Uv run python scripts/normalize_faostat.py
        & $Uv run python scripts/satellite_import.py
        Remove-Item Env:CODEX_DB_ADMIN_DSN
        foreach ($g in 'GRANT CONNECT ON DATABASE agriculture_app TO agricultural_agent',
                       'GRANT USAGE ON SCHEMA public TO agricultural_agent',
                       'GRANT SELECT ON public.normalized_agricultural TO agricultural_agent',
                       'GRANT SELECT ON public.satellite_agricultural TO agricultural_agent',
                       'GRANT SELECT ON public.country_agricultural TO agricultural_agent') {
            & "$PgBin\psql.exe" -h 127.0.0.1 -U postgres -d agriculture_app -c $g
        }
    } *>&1 | Out-File -Encoding utf8 "$Results\full_setup.log"
    Remove-Item Env:PGPASSWORD
}

# The project's own automated tests (free)
$env:CODEX_DB_TEST_DSN = ((Get-Content .env | Where-Object { $_ -match '^CODEX_DB_DSN=' }) -replace '^CODEX_DB_DSN=', '').Trim('"', "'")
& $Uv run pytest -q -p no:cacheprovider *>&1 | Out-File -Encoding utf8 "$Results\project_tests.log"
Remove-Item Env:CODEX_DB_TEST_DSN

# The Windows tests in this folder
$filter = if ($SkipLLM) { @('-m', 'not llm') } else { @() }
& $Uv run pytest docs/windows_tests/tests -v -p no:cacheprovider @filter *>&1 | Out-File -Encoding utf8 "$Results\windows_tests.log"

# Optional: the project's 20 reference questions (paid)
if ($Evaluate) {
    & $Uv run python scripts/evaluate.py --live --output "$Results\evaluation.json" *>&1 | Out-File -Encoding utf8 "$Results\evaluation.log"
}

Remove-Item Env:WT_ADMIN_PASSWORD
# Hide any connection password that a failing test printed.
Get-ChildItem $Results -File -Include *.log, *.json -Recurse | ForEach-Object {
    (Get-Content $_.FullName -Raw) -replace '(password=)[^\s''"]+', '$1***' | Set-Content -Encoding utf8 $_.FullName
}
"Project tests: " + (Get-Content "$Results\project_tests.log" | Where-Object { $_.Trim() } | Select-Object -Last 1)
"Windows tests: " + (Get-Content "$Results\windows_tests.log" | Where-Object { $_.Trim() } | Select-Object -Last 1)
