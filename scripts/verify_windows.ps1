param(
    [string]$Output = 'build/windows-evidence',
    # Hosted builds run the two halves on separate machines, and both must pass.
    # scripts/merge_windows_acceptance.py joins them. The default runs everything.
    [ValidateSet('all','first','second')][string]$Part = 'all'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$evidence = [System.IO.Path]::GetFullPath((Join-Path $root $Output))
New-Item -ItemType Directory -Force $evidence | Out-Null
$version = (python -c 'from icstudio import __version__; print(__version__)').Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not resolve the application version.' }
$commit = (git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not resolve the source commit.' }
$setupPath = "dist/installers/IC-Design-Studio-$version-Windows-x64-Setup.exe"
if (-not (Test-Path $setupPath)) { throw "Build the exact Windows installer first: $setupPath" }
$setup = Get-Item $setupPath
$setupSha256 = (Get-FileHash $setup.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
$probes = @()
$install = Join-Path $evidence 'Installed App With Spaces'
function Wait-Checked([string]$Program,[string]$Arguments) {
    $p = Start-Process -FilePath $Program -ArgumentList $Arguments -PassThru
    if (-not $p.WaitForExit(120000)) { Stop-Process -Id $p.Id -Force; throw "$Program timed out" }
    if ($p.ExitCode -ne 0) { throw "$Program exited with $($p.ExitCode)" }
}
Wait-Checked $setup.FullName "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$install`" /TASKS=`"desktopicon,associate`" /LOG=`"$evidence\install.log`""
$exe = Join-Path $install 'ICDesignStudio.exe'
if (-not (Test-Path $exe)) { throw 'Installed executable is missing.' }
foreach ($scale in @('1','1.5','2')) {
    $env:QT_SCALE_FACTOR = $scale
    Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    try { Wait-Checked $exe "--release-test `"$evidence\dpi-$scale`"" }
    catch {
        $failedReport = "$evidence\dpi-$scale\release-test.json"
        if (Test-Path $failedReport) { Get-Content $failedReport -Raw | Write-Output }
        throw
    }
    $report = Get-Content "$evidence\dpi-$scale\release-test.json" -Raw | ConvertFrom-Json
    if ($report.status -ne 'passed' -or $report.frozen -ne $true -or $report.version -ne $version -or $report.build.commit -ne $commit -or $report.build.dirty -ne $false) { throw 'Installed application probe does not match the exact clean build.' }
    $probes += $report
}
Remove-Item Env:QT_SCALE_FACTOR -ErrorAction SilentlyContinue
if ($Part -ne 'second') {
python scripts/verify_packaged_vga.py --executable "$exe" --output "$evidence/vga"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows VGA qualification failed.' }
python scripts/verify_frozen_physical.py --executable "$exe" --pdk build/physical-adapter/sky130A --out "$evidence/physical" --expected-commit "$commit"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows physical qualification failed.' }
python scripts/verify_frozen_mim.py --executable "$exe" --physical-pdk build/physical-adapter/sky130A --expected-commit "$commit" --out "$evidence/mim"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows MiM editor and native layout acceptance failed.' }
python scripts/qualify_installed_sky130_mim_public_drc.py --gui "$evidence/mim" --expected-commit "$commit" --out "$evidence/mim-public-drc"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows MiM public geometry acceptance failed.' }
python scripts/qualify_installed_sky130_mim_electrical.py --gui-root "$evidence/mim" --expected-commit "$commit" --out "$evidence/mim-electrical"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows MiM electrical acceptance failed.' }
python scripts/verify_installed_mim.py --gui "$evidence/mim" --public "$evidence/mim-public-drc" --electrical "$evidence/mim-electrical" --expected-commit "$commit" --out "$evidence/mim-acceptance.json"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows MiM evidence does not describe one complete selected workflow.' }
python scripts/qualify_installed_sky130_esd.py --executable "$exe" --expected-commit "$commit" --timeout 2400 --out "$evidence/optional-esd"
if ($LASTEXITCODE -ne 0) { throw "Installed optional ESD workflow failed." }
python scripts/qualify_installed_sky130_esd.py --executable "$exe" --expected-commit "$commit" --bundled-default --timeout 2400 --out "$evidence/default-esd"
if ($LASTEXITCODE -ne 0) { throw 'Installed bundled default ESD workflow and saved revision compatibility failed.' }
$pw2dnEngine = Join-Path $install '_internal/icstudio/assets/runtime/ngspice/ngspice.exe'
$pw2dnExecutableSha256 = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
python scripts/qualify_installed_sky130_pw2dn.py --executable "$exe" --executable-sha256 "$pw2dnExecutableSha256" --engine "$pw2dnEngine" --engine-sha256 86c9ea5f645ca919e305639fa7bdb522355364c424d14e197f1ade617feb3453 --commit "$commit" --timeout 900 --out "$evidence/pw2dn"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows pw2dn GUI, predecessor and native electrical acceptance failed.' }
python scripts/verify_frozen_ihp_cmim.py --executable "$exe" --expected-commit "$commit" --timeout 900 --out "$evidence/ihp-cmim"
if ($LASTEXITCODE -ne 0) { throw 'Installed IHP capacitor catalog and both native checker routes failed.' }
python scripts/verify_frozen_device_classes.py --executable "$exe" --distribution-root "$install" --candidate "$commit" --physical-pdk build/physical-adapter/sky130A --output "$evidence/device-classes"
if ($LASTEXITCODE -ne 0) { throw 'Installed capacitor arrays and grouped MOS layout acceptance failed.' }
}
if ($Part -ne 'first') {
python scripts/verify_frozen_ihp_resistors.py --executable "$exe" --expected-commit "$commit" --timeout 3600 --out "$evidence/ihp-resistors"
if ($LASTEXITCODE -ne 0) { throw 'Installed IHP resistor editor and managed native acceptance failed.' }
python scripts/verify_frozen_ihp_guard_corner.py --executable "$exe" --expected-commit "$commit" --timeout 900 --out "$evidence/ihp-guard-corner"
if ($LASTEXITCODE -ne 0) { throw 'Installed corner-safe IHP guard routing acceptance failed.' }
python scripts/verify_frozen_metal_resistors.py --executable "$exe" --physical-pdk build/physical-adapter/sky130A --expected-commit "$commit" --timeout 2400 --out "$evidence/metal-resistors"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows resistor editor and fresh native layout acceptance failed.' }
python scripts/qualify_installed_sky130_metal_resistors.py --gui-root "$evidence/metal-resistors" --expected-commit "$commit" --out "$evidence/metal-resistors-electrical"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows resistor electrical acceptance failed.' }
python scripts/verify_installed_metal_resistors.py --gui "$evidence/metal-resistors" --electrical "$evidence/metal-resistors-electrical" --expected-commit "$commit" --out "$evidence/metal-resistors-acceptance.json"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows resistor evidence does not describe one complete selected workflow.' }
python scripts/verify_frozen_metal_parallel.py --executable "$exe" --physical-pdk build/physical-adapter/sky130A --expected-commit "$commit" --timeout 2400 --out "$evidence/metal-parallel"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows physical resistor arrays and routed editing acceptance failed.' }
python scripts/qualify_installed_metal_parallel.py --gui-root "$evidence/metal-parallel" --expected-commit "$commit" --out "$evidence/metal-parallel-electrical"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows actual-array electrical acceptance failed.' }
python scripts/verify_installed_metal_parallel.py --gui "$evidence/metal-parallel" --electrical "$evidence/metal-parallel-electrical" --expected-commit "$commit" --out "$evidence/metal-parallel-acceptance.json"
if ($LASTEXITCODE -ne 0) { throw 'Installed Windows array evidence does not describe one complete selected workflow.' }
}
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'IC Design Studio\IC Design Studio.lnk'
if (-not (Test-Path $shortcut)) { throw 'Start menu shortcut is missing.' }
$shell = New-Object -ComObject WScript.Shell
if ($shell.CreateShortcut($shortcut).TargetPath -ne $exe) { throw 'Start menu shortcut points to the wrong executable.' }
$command = (Get-Item 'HKCU:\Software\Classes\ICDesignStudio.Project\shell\open\command').GetValue('')
if ($command -ne "`"$exe`" --project `"%1`"") { throw 'Project association command is incorrect.' }
$invitationCommand = (Get-Item 'HKCU:\Software\Classes\icstudio\shell\open\command').GetValue('')
if ($invitationCommand -ne "`"$exe`" --join `"%1`"") { throw 'Invitation protocol command is incorrect.' }
Wait-Checked (Join-Path $install 'unins000.exe') "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=`"$evidence\uninstall.log`""
if (Test-Path $exe) { throw 'Uninstall left the application executable behind.' }
if (Test-Path 'HKCU:\Software\Classes\icstudio') { throw 'Uninstall left the invitation protocol registered.' }
if ((Get-FileHash $setup.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ne $setupSha256) { throw 'Installer changed during acceptance execution.' }
$record = @{status='passed';version=$version;commit=$commit;installer=$setup.Name;installer_sha256=$setupSha256;probes=$probes;installed=$true;shortcuts=$true;association=$true;dpi=@(100,150,200);simulation=$true;uninstalled=$true;signing='not configured'}
if ($Part -ne 'second') {
    $record += @{
        vga=(Get-Content "$evidence/vga/probe/vga-test.json" -Raw | ConvertFrom-Json)
        mim=(Get-Content "$evidence/mim-acceptance.json" -Raw | ConvertFrom-Json)
        optional_esd=(Get-Content "$evidence/optional-esd/acceptance.json" -Raw | ConvertFrom-Json)
        default_esd=(Get-Content "$evidence/default-esd/acceptance.json" -Raw | ConvertFrom-Json)
        pw2dn=(Get-Content "$evidence/pw2dn/verification.json" -Raw | ConvertFrom-Json)
        ihp_cmim=(Get-Content "$evidence/ihp-cmim/verification.json" -Raw | ConvertFrom-Json)
        device_classes=(Get-Content "$evidence/device-classes/verification.json" -Raw | ConvertFrom-Json)
    }
}
if ($Part -ne 'first') {
    $record += @{
        ihp_resistors=(Get-Content "$evidence/ihp-resistors/verification.json" -Raw | ConvertFrom-Json)
        ihp_guard_corner=(Get-Content "$evidence/ihp-guard-corner/verification.json" -Raw | ConvertFrom-Json)
        metal_resistors=(Get-Content "$evidence/metal-resistors-acceptance.json" -Raw | ConvertFrom-Json)
        metal_parallel=(Get-Content "$evidence/metal-parallel-acceptance.json" -Raw | ConvertFrom-Json)
    }
}
$recordName = 'windows-release.json'
if ($Part -ne 'all') { $record.part = $Part; $recordName = "windows-release-$Part.json" }
$record | ConvertTo-Json -Depth 30 | Set-Content (Join-Path $evidence $recordName)
