# Prepare a private, unmodified Python runtime. No machine-wide installation.
param([string]$PythonExe)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$null=New-Item -ItemType Directory -Path '.build/python-msi' -Force
$hashes=@{
    core='5B93AF25F39A9A53DB71BB33B22B2827D18F44B8737075AE2B27E3F93B2E1014'
    exe='4C1AEFF95B87324A2A2698CF83BC57F2C42B200E2D9A81E19A245F85DD6BB7DC'
    lib='1FA28D290402E2CFF5198A06E1C6C76557C2413B4B31FBD54D3B5B295EEAE15A'
    tcltk='F2DDBB369A6CED92D0AF547EC016EA26F2EAA97CE30100C0CECD3CF270B59E22'
}
foreach ($n in $hashes.Keys) {
    $dest=".build/python-msi/$n.msi"
    if(!(Test-Path -LiteralPath $dest)){
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.13.12/amd64/$n.msi" -UseBasicParsing -OutFile $dest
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
