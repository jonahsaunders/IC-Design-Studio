# Run from an x64 Python 3.12 environment with requirements-build.txt installed.
param([switch]$SkipBuild, [string]$SigningThumbprint = $env:ICSTUDIO_SIGNING_THUMBPRINT,
      [string]$TimestampServer = $env:ICSTUDIO_TIMESTAMP_SERVER)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
function Run-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with $LASTEXITCODE" }
}
function Protect-StudioBinary([string]$Path) {
    if (-not $SigningThumbprint) {
        Write-Warning "Unsigned engineering preview. $Path"
        return
    }
    if ($SigningThumbprint -notmatch '^[0-9a-fA-F]{40}$' -or $TimestampServer -notmatch '^https://\S+$') {
        throw 'Set a certificate thumbprint and HTTPS timestamp server before signing.'
    }
    $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$SigningThumbprint" -ErrorAction Stop
    if (-not $certificate.HasPrivateKey) { throw 'The selected certificate has no accessible signing key.' }
    $tool = Get-Command signtool.exe -ErrorAction Stop
    Run-Checked $tool.Source @('sign','/sha1',$SigningThumbprint,'/fd','SHA256','/tr',$TimestampServer,'/td','SHA256',$Path)
    Run-Checked $tool.Source @('verify','/pa','/all','/v',$Path)
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $SigningThumbprint -or
        -not $signature.TimeStamperCertificate) { throw "Invalid or untimestamped signature on $Path" }
}
if (-not $SkipBuild) {
    Run-Checked python @('scripts/stage_windows_ngspice.py','--ensure')
    Run-Checked python @('scripts/check_simulation_assets.py')
    $env:ICSTUDIO_TEST_NGSPICE = (Resolve-Path 'icstudio/assets/runtime/ngspice/ngspice.exe').Path
    $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $vswhere) {
        $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        if ($vs) {
            Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
            Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
            Set-Location $root
        }
    }
    Run-Checked python @('scripts/build_native.py')
    Run-Checked python @('-m','unittest','discover','-s','tests','-p','test_*.py')
    Run-Checked python @('scripts/package.py')
}
$version = (& python -c 'from icstudio import __version__; print(__version__)').Trim()
Run-Checked python @('scripts/check_simulation_assets.py','--bundle','dist/ICDesignStudio/_internal','--runtime')
Run-Checked python @('scripts/release_archives.py','--output','dist/installers')
$sourceArchive = "dist/installers/IC-Design-Studio-$version-Source.zip"
$embeddedSource = "dist/ICDesignStudio/IC-Design-Studio-$version-Source.zip"
Copy-Item -LiteralPath $sourceArchive -Destination $embeddedSource -Force
Copy-Item LICENSE,README.md,THIRD_PARTY_NOTICES.md 'dist/ICDesignStudio/' -Force
$iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) { $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { throw 'Install Inno Setup 6 from https://jrsoftware.org/isinfo.php, then rerun with -SkipBuild.' }
Protect-StudioBinary 'dist/ICDesignStudio/ICDesignStudio.exe'
Run-Checked $iscc @("/DAppVersion=$version",'packaging/windows/installer.iss')
Protect-StudioBinary "dist/installers/IC-Design-Studio-$version-Windows-x64-Setup.exe"
# The installer contains source. Portable users get the same source as a
# separate download, keeping the executable archive under the release asset limit.
Remove-Item -LiteralPath $embeddedSource
try {
    Compress-Archive -LiteralPath 'dist/ICDesignStudio' -DestinationPath "dist/installers/IC-Design-Studio-$version-Windows-x64-Portable.zip" -Force
} finally {
    Copy-Item -LiteralPath $sourceArchive -Destination $embeddedSource -Force
}
Get-ChildItem dist/installers -File | Where-Object { $_.Extension -in '.zip','.exe' } | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLower())  $(Split-Path $_.Path -Leaf)" } | Set-Content dist/installers/SHA256SUMS-Windows.txt
