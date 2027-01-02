# For Windows test copies / dedicated CI only. No release/publish operation.
param([Parameter(Mandatory=$true)][string]$AppRoot)
$ErrorActionPreference = "Stop"
$base = (Resolve-Path $AppRoot).Path
Push-Location $base
try {
    & .\runtime\windows-x64\python.exe -X utf8 .\verify_windows_trial.py
    if ($LASTEXITCODE -ne 0) { throw "Preflight failed" }
    & .\runtime\windows-x64\python.exe -c "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; k=Ed25519PrivateKey.generate(); k.public_key().verify(k.sign(b'test'),b'test')"
    if ($LASTEXITCODE -ne 0) { throw "Ed25519 test failed" }
    & .\Neulbom.exe --check --no-browser
    if ($LASTEXITCODE -ne 0) { throw "EXE preflight failed" }
    # In this extracted verification copy only, avoid TV browser/ticker/install side effects.
    $tvConfig = Join-Path $base 'tv_m2/config.json'
    $tvOriginal = [IO.File]::ReadAllBytes($tvConfig)
    $tv = Get-Content -Raw -LiteralPath $tvConfig | ConvertFrom-Json
    $tv | Add-Member -Force -NotePropertyName auto_open_browser -NotePropertyValue $false
    $tv | Add-Member -Force -NotePropertyName auto_install_streamlink -NotePropertyValue $false
    $tv | Add-Member -Force -NotePropertyName ticker_enabled -NotePropertyValue $false
    $tv | Add-Member -Force -NotePropertyName news_ticker_enabled -NotePropertyValue $false
    [IO.File]::WriteAllText($tvConfig, ($tv | ConvertTo-Json -Depth 20), [Text.UTF8Encoding]::new($false))
    $app = Start-Process -FilePath (Join-Path $base "Neulbom.exe") -ArgumentList "--no-browser" -WorkingDirectory $base -PassThru
    $ready = $false
    try {
        for ($i=0; $i -lt 45; $i++) {
            Start-Sleep -Seconds 2
            if ($app.HasExited) { throw "Launcher ended before hub started" }
            try {
                $state = Invoke-RestMethod "http://127.0.0.1:8890/api/hub/state" -TimeoutSec 3
                if ($state.ok -and $state.modules.Count -eq 7) { $ready = $true; break }
            } catch {}
        }
        if (!$ready) { throw "Hub did not start" }
        $page=Invoke-WebRequest "http://127.0.0.1:8890/" -TimeoutSec 5 -UseBasicParsing
        if ($page.StatusCode -ne 200 -or $page.Content.Length -lt 1000) { throw "Hub page not rendered" }
        Write-Host "WINDOWS_EXE_HUB_HTTP_PASS"
        # Start each web module through the actual Windows hub. Do not open a live channel.
        foreach ($n in @(1,3,4,5,6,2)) {
            $id = "m$n"
            $body = @{id=$id} | ConvertTo-Json -Compress
            $opened = Invoke-RestMethod "http://127.0.0.1:8890/api/hub/open_module" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 30
            if (!$opened.ok) { throw "Module failed: $id" }
            $port = 8890 + $n
            $path = if ($n -eq 2) { '/tv' } else { '/' }
            $modulePage = Invoke-WebRequest "http://127.0.0.1:${port}$path" -UseBasicParsing -TimeoutSec 10
            if ($modulePage.StatusCode -ne 200 -or $modulePage.Content.Length -lt 1000) { throw "Module form failed: $id" }
            Write-Host "WINDOWS_MODULE_HTTP_PASS $id"
        }
        $tvHealth = Invoke-RestMethod "http://127.0.0.1:8892/api/health" -TimeoutSec 5
        if ($null -eq $tvHealth) { throw "TV health unavailable" }
        $stopped = Invoke-RestMethod "http://127.0.0.1:8890/api/hub/stop_all" -Method Post -ContentType 'application/json' -Body '{}' -Headers @{Origin='http://127.0.0.1:8890';'X-Neulbom'='games'} -TimeoutSec 40
        if (!$stopped.ok) { throw "Module shutdown failed" }
        Write-Host "WINDOWS_SIX_WEB_MODULES_PASS"
    } finally {
        if ($ready -and !$app.HasExited) {
            try { Invoke-RestMethod "http://127.0.0.1:8890/api/shutdown" -Method Post -ContentType 'application/json' -Body '{}' -TimeoutSec 5 | Out-Null } catch {}
        }
        if (!$app.WaitForExit(15000)) { throw "Launcher did not stop; inspect isolated test process only" }
        [IO.File]::WriteAllBytes($tvConfig, $tvOriginal)
    }
    $gd = Join-Path $base 'games7\portable\Godot_v4.8-stable_win64_console.exe'
    $version = & $gd --version
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^4\.8(\.\d+)?\.stable') { throw "Godot version mismatch" }
    $project = Join-Path $base 'games7\happack_10in1_v44'
    if (!(Test-Path $project)) {
        Expand-Archive -LiteralPath (Join-Path $base 'games7\HapPack_10in1_v4.4_SAM.zip') -DestinationPath (Join-Path $base 'games7')
    }
    & $gd --headless --path $project --import
    if ($LASTEXITCODE -ne 0) { throw "Godot import failure" }
    $tests = @('res://scenes/main_menu.tscn','res://games/arkanoid/scenes/main.tscn','res://games/frogger/scenes/main.tscn','res://games/galaxian/scenes/main.tscn','res://games/maze/scenes/main.tscn','res://games/persia/scenes/main.tscn','res://games/puzzle/scenes/main.tscn','res://games/raccoon/scenes/main.tscn','res://games/relic/scenes/main.tscn','res://games/tank/scenes/main.tscn','res://games/vault/scenes/main.tscn')
    foreach ($scene in $tests) {
        $out = & $gd --headless --path $project --script (Join-Path $base 'graceful_smoke.gd') -- $scene 2>&1
        $code = $LASTEXITCODE
        $out | Write-Host
        if ($code -ne 0 -or (($out -join ' ') -notmatch 'NEULBOM_SCENE_OK') -or (($out -join ' ') -match 'ERROR:|WARNING:')) { throw "Godot scene failure: $scene" }
    }
    Write-Host "WINDOWS_GODOT_11_HEADLESS_SCENES_PASS"
} finally {
    Pop-Location
}
