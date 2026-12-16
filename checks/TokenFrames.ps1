param([Parameter(Mandatory)][string]$First, [Parameter(Mandatory)][string]$Second)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$previous=$null
foreach ($path in $First,$Second) {
    $dir=(Resolve-Path -LiteralPath $path).Path
    $run=Get-Content "$dir/scene.json" -Raw | ConvertFrom-Json
    if (!$run.assetOk -or !$run.isolated -or $run.tokenCount -ne 1 -or !$run.tokenMvid) {throw "Invalid scene $dir"}
    if ($previous -and ($previous.pid -eq $run.pid -or $previous.tokenMvid -ne $run.tokenMvid -or
        $previous.area -ne $run.area -or $previous.assetGuid -ne $run.assetGuid)) {throw 'Expected cold reload of the same token and area'}
    $previous=$run
    # Fixed camera and UI scale. Reject empty frames and the fallback Agate icon.
    foreach ($name in 'inventory','scene') {
        $im=[Drawing.Bitmap]::FromFile("$dir/$name.png")
        try {
            if ($name -eq 'inventory') {
                if ($im.Width -ne 3440 -or $im.Height -ne 1440) {throw 'Expected 3440x1440 inventory'}
                $rect=[Drawing.Rectangle]::new(2110,105,810,310)
                $blue=$im.GetPixel(2183,354)
                $flag=$im.GetPixel(2201,343)
                $gold=$im.GetPixel(2168,340)
            } else {
                if ($im.Width -ne 1024 -or $im.Height -ne 1024) {throw 'Expected 1024x1024 scene'}
                $rect=[Drawing.Rectangle]::new(60,340,904,350)
                $blue=$im.GetPixel(210,485)
                $flag=$im.GetPixel(294,450)
                $gold=$im.GetPixel(687,493)
            }
            if ($blue.B -lt $blue.R+15 -or $flag.R -lt $flag.G+40 -or $gold.R -lt $gold.B+30) {
                throw "Token colours missing in $dir/$name.png"
            }
            $detail=$im.Clone($rect,$im.PixelFormat)
            try {$detail.Save("$dir/$name-detail.png",[Drawing.Imaging.ImageFormat]::Png)}
            finally {$detail.Dispose()}
        } finally {$im.Dispose()}
    }
    "PASS inventory and scene PID=$($run.pid) frame=$($run.frame)"
}
