# Pack one source illustration into the three PNGs consumed by WotR's PortraitData.
param(
    [Parameter(Mandatory)][string]$Image,
    [Parameter(Mandatory)][string]$Destination,
    [ValidateRange(0,1)][double]$Center=0.5,
    [ValidateRange(0,0.95)][double]$Top=0,
    [ValidateRange(0.05,1)][double]$Head=0.25,
    [ValidateRange(0.05,1)][double]$Bust=0.52
)
$ErrorActionPreference='Stop'
if ($Head -gt $Bust -or $Top+$Bust -gt 1) {throw 'Head and bust must fit within the source'}
Add-Type -AssemblyName System.Drawing
$source=[Drawing.Bitmap]::FromFile((Resolve-Path -LiteralPath $Image).Path)
try {
    $out=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
    if (Test-Path -LiteralPath $out) {throw "Choose a new output directory, found $out"}
    $stage=[IO.Directory]::CreateDirectory($out+'.'+[guid]::NewGuid().ToString('N'))
    foreach ($spec in @(@('Small',185,242,$Head),@('Medium',330,432,$Bust),@('Fulllength',692,1024,1))) {
        $name,$w,$h,$fraction=$spec
        $height=[math]::Min($source.Height*[double]$fraction, $source.Width*$h/[double]$w)
        $width=$height*$w/$h
        $left=[math]::Clamp($Center*$source.Width-$width/2,0.0,$source.Width-$width)
        $y=if ($name -eq 'Fulllength') {($source.Height-$height)/2} else {$Top*$source.Height}
        $target=[Drawing.Bitmap]::new($w,$h)
        try {
            $graphics=[Drawing.Graphics]::FromImage($target)
            try {
                $graphics.InterpolationMode='HighQualityBicubic'
                $graphics.PixelOffsetMode='HighQuality'
                $graphics.DrawImage($source,[Drawing.RectangleF]::new(0,0,$w,$h),
                    [Drawing.RectangleF]::new($left,$y,$width,$height),[Drawing.GraphicsUnit]::Pixel)
            } finally {$graphics.Dispose()}
            $target.Save((Join-Path $stage.FullName "$name.png"),[Drawing.Imaging.ImageFormat]::Png)
        } finally {$target.Dispose()}
    }
    [IO.Directory]::Move($stage.FullName,$out)
    $out
} finally {
    $source.Dispose()
    if ($stage -and [IO.Directory]::Exists($stage.FullName)) {
        foreach ($name in 'Small','Medium','Fulllength') {[IO.File]::Delete((Join-Path $stage.FullName "$name.png"))}
        [IO.Directory]::Delete($stage.FullName)
    }
}
