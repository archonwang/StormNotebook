# Prepare a private, unmodified Python runtime. No machine-wide installation.
param([string]$PythonExe)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$null=New-Item -ItemType Directory -Path '.build/python-msi' -Force
$hashes=@{
    core='592AF28B25B8142111B3600C82792F778FFB522B12768170A205FB90E40C72E8'
    exe='985E3CE8B3F0A432FDADFA5AACAC506635816C5D24A36FD6222B9E390DA279D5'
    lib='7D047AE8B57857E33C3827FE77B052297E61BDAB6B3FD4FECD343C3C30E3A8FF'
    tcltk='AE3E5F9DD998B36D14655CD3444D0AF906C1849C60AEE40994EEB1E460A3CABF'
}
foreach ($n in $hashes.Keys) {
    $dest=".build/python-msi/$n.msi"
    if(!(Test-Path -LiteralPath $dest)){
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.13.17/amd64/$n.msi" -UseBasicParsing -OutFile $dest
    }
    if((Get-FileHash -LiteralPath $dest).Hash -ne $hashes[$n]){throw "Package hash mismatch: $n"}
    $sig=Get-AuthenticodeSignature -FilePath $dest
    if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation'){
        throw "Package signature mismatch: $n"
    }
}
if ($PythonExe) {
    & $PythonExe -E -B tools/extract_msi.py
} elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
    py -3.13 -E -B tools/extract_msi.py
} else {
    python.exe -E -B tools/extract_msi.py
}
if($LASTEXITCODE){throw 'Extraction failed'}
