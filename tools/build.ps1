# Run from a source checkout with Python 3.13 x64 and the .NET 10 SDK.
param([string]$PythonExe)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
# Prefer the SDK unpacked into .build/dotnet-sdk, then fall back to PATH.
$candidates=@(Join-Path (Get-Location) '.build/dotnet-sdk/dotnet.exe')
$onPath=Get-Command dotnet.exe -ErrorAction SilentlyContinue
if ($onPath) {$candidates+=$onPath.Source}
$Dotnet=$candidates | Where-Object {(Test-Path -LiteralPath $_) -and (& $_ --list-sdks 2>$null) -match '^10\.'} | Select-Object -First 1
if (!$Dotnet) {throw '.NET 10 SDK not found: unpack it to .build/dotnet-sdk or add it to PATH'}
if (!$PythonExe) {
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        $PythonExe = py -3.13 -E -c "import sys; print(sys.executable)"
    } else {
        $PythonExe = (Get-Command python.exe).Source
    }
}
& $PythonExe -E -c "import sys, tkinter; assert sys.version_info[:2] == (3,13) and sys.maxsize > 2**32"
if ($LASTEXITCODE) {throw 'Python 3.13 x64 with Tk is required'}
& $PythonExe -E -m pip install -r requirements.txt --target vendor --no-compile --upgrade --no-deps
if ($LASTEXITCODE) {throw 'Python dependencies failed'}
$target='vendor/HeroesDecode/tools/net10.0/any'
foreach ($helper in 'Lobby','Chat') {
    & $Dotnet build tools/Bridge.csproj --configuration Release -p:Helper=$helper "-p:BaseIntermediateOutputPath=obj/$helper/" -p:UseAppHost=false -o $target
    if ($LASTEXITCODE) {throw "$helper build failed"}
}
$compiler=Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
& $compiler /nologo /utf8output /codepage:65001 /target:winexe /optimize+ /out:Overlay.exe /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll Overlay.cs
if ($LASTEXITCODE) {throw 'Overlay build failed'}
& $PythonExe -E -B -X utf8 tools/smoke.py
if ($LASTEXITCODE) {throw 'Smoke test failed'}
& $PythonExe -E -B -X utf8 tools/test_situation.py
if ($LASTEXITCODE) {throw 'Situation tests failed'}
& $PythonExe -E -B -X utf8 tools/test_brief.py
if ($LASTEXITCODE) {throw 'Brief tests failed'}
