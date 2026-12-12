param([switch]$Cuda,[switch]$Build,[switch]$Demucs)
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
function Invoke-CheckedUv {
    & uv @args
    if ($LASTEXITCODE -ne 0) {throw "uv failed ($LASTEXITCODE)"}
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    & winget install -e --id astral-sh.uv --scope user
    if ($LASTEXITCODE -ne 0) {throw "Install uv or use the packaged EXE."}
    $env:Path+=";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
}
$root=Join-Path $env:LOCALAPPDATA "Harmonia"
if ($Demucs) {
    $stem=Join-Path $root "demucs"
    if (!(Test-Path "$stem\Scripts\python.exe")) {Invoke-CheckedUv venv "$stem" --python 3.12}
    Invoke-CheckedUv pip install --python "$stem\Scripts\python.exe" numpy==2.2.6 torch==2.8.0 torchaudio==2.8.0
    $model=Join-Path $stem "hdemucs.pt"
    if (!(Test-Path $model)) {
        Invoke-WebRequest "https://download.pytorch.org/torchaudio/models/hdemucs_high_trained.pt" -OutFile $model
    }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $model).Hash -ne "A004B2790D73FFEAA535DB458A1A79B539DFDBAFBCCC31F275D07E632EBD7816") {throw "Invalid checkpoint"}
    if (!$Build -and !$Cuda) {return}
}
if ($Cuda) {
    $runtime=Join-Path $root "cuda"
    if (!(Test-Path "$runtime\Scripts\python.exe")) {Invoke-CheckedUv venv "$runtime" --python 3.12}
    Invoke-CheckedUv pip install --python "$runtime\Scripts\python.exe" -r cuda.txt
    if (!$Build) {return}
}
$venv=Join-Path $root "dev"
if (!(Test-Path "$venv\Scripts\python.exe")) {Invoke-CheckedUv venv "$venv" --python 3.12}
$py=Join-Path $venv "Scripts\python.exe"
Invoke-CheckedUv pip install --python "$py" -r requirements.txt pytest==9.2.0
if (!(Test-Path "model\nmp.onnx")) { & $py tools\model.py }
if ($LASTEXITCODE -ne 0) {throw "Basic Pitch model installation failed"}
if ($Build) {
    Invoke-CheckedUv pip install --python "$py" pyinstaller==6.22.3 pillow==13.0.0
    & $py tools\build.py
    if ($LASTEXITCODE -ne 0) {throw "Build failed"}
} else {
    & $py main.py
}
