# Make a 75-second 1080p walkthrough using the same images and captions as the gallery.
# Run in Windows PowerShell 5.1 on a desktop with FFmpeg and Python.
param([string]$Python = 'python', [string]$Output = 'build/Studio-Complete.mp4', [switch]$FramesOnly)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
Add-Type -AssemblyName System.Drawing
$scenes = & $Python -c 'import json;from icstudio.studio_tour import SCENES;print(json.dumps(SCENES))' | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $scenes.Count -ne 6) { throw 'Missing scene list.' }
$timeline = @()
$folder = New-Item -ItemType Directory -Path ('build/tour-' + [guid]::NewGuid().ToString('N'))
$accent = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#65D6BD'))
$quiet = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#BACCDC'))
$small = [Drawing.Font]::new('Segoe UI',21,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$title = [Drawing.Font]::new('Segoe UI',52,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$body = [Drawing.Font]::new('Segoe UI',31,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
for ($i=0; $i -lt $scenes.Count; $i++) {
    $scene = $scenes[$i]
    $frame = [Drawing.Bitmap]::new(1920,1080)
    $g = [Drawing.Graphics]::FromImage($frame)
    $g.Clear([Drawing.ColorTranslator]::FromHtml('#101C28'))
    $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawString('IC DESIGN STUDIO     /     COMPLETE', $small, $accent, 72, 68)
    $g.DrawString(('0{0}    /    06' -f ($i+1)), $small, $quiet, 72, 248)
    $g.DrawString($scene[1], $title, [Drawing.Brushes]::White, [Drawing.RectangleF]::new(69,305,466,190))
    $g.DrawString($scene[2], $body, $quiet, [Drawing.RectangleF]::new(72,540,450,385))
    for ($j=0; $j -lt 6; $j++) {
        $bar = if ($i -eq $j) { $accent } else { [Drawing.Brushes]::DarkSlateGray }
        $g.FillRectangle($bar, 74+($j*70), 965, 57, 6)
    }
    $source = [Drawing.Image]::FromFile((Resolve-Path -LiteralPath ('docs/images/' + $scene[3])).Path)
    $scale = [Math]::Min(1270/$source.Width,960/$source.Height)
    $width = [int]($source.Width*$scale)
    $height = [int]($source.Height*$scale)
    $g.DrawImage($source,[Drawing.Rectangle]::new([int](1210-$width/2),[int](540-$height/2),$width,$height))
    $path = Join-Path $folder.FullName "$i.png"
    $frame.Save($path,[Drawing.Imaging.ImageFormat]::Png)
    $source.Dispose()
    $g.Dispose()
    $frame.Dispose()
    $timeline += "file '$i.png'"
    $timeline += "duration $($scene[0])"
}
$timeline += "file '5.png'"
$list = Join-Path $folder.FullName 'tour.txt'
$timeline | Set-Content -LiteralPath $list -Encoding Ascii
if ($FramesOnly) { Write-Output $folder.FullName; return }
& ffmpeg -hide_banner -loglevel error -n -f concat -safe 1 -i $list -t 75 -vf 'fps=24,format=yuv420p' -c:v libx264 -preset fast -tune stillimage -crf 17 -movflags +faststart $Output
if ($LASTEXITCODE -ne 0) { throw 'Could not encode tour.' }
Get-FileHash -LiteralPath $Output -Algorithm SHA256
