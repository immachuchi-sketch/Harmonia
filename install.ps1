param([switch]$Cuda,[switch]$Build,[switch]$Demucs,[switch]$UVR,[switch]$CpuOnly,[switch]$Legacy)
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
if ($UVR) {
    $uvrRoot=Join-Path $root "uvr"
    $uvrPy=Join-Path $uvrRoot "Scripts/python.exe"
    if (!(Test-Path $uvrPy)) {Invoke-CheckedUv venv "$uvrRoot" --python 3.12}
    $common=@("hyper-connections==0.4.11","audioread==3.1.0","librosa==0.11.0","numpy==2.2.6")
    if ($CpuOnly -or !(Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
        Invoke-CheckedUv pip install --python $uvrPy "torch==2.8.0" "torchvision==0.23.0" "torchaudio==2.8.0" "audio-separator[cpu]==0.49.1" "onnxruntime==1.22.0" @common
    } else {
        Invoke-CheckedUv pip install --python $uvrPy --index https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match "torch==2.8.0+cu128" "torchvision==0.23.0+cu128" "torchaudio==2.8.0+cu128" "audio-separator[gpu]==0.49.1" "onnxruntime-gpu==1.22.0" @common
    }
    & $uvrPy -I tools/extensions.py
    if ($LASTEXITCODE -ne 0) {throw "UVR extensions installation failed"}
    & $uvrPy -I -c "import torch; from audio_separator.separator import Separator; print('UVR ready', 'CUDA' if torch.cuda.is_available() else 'CPU')"
    if ($LASTEXITCODE -ne 0) {throw "UVR runtime installation failed"}
    if (!$Build -and !$Cuda -and !$Demucs) {return}
}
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
if ($Legacy) {
    & $py main.py
    if ($LASTEXITCODE -ne 0) {throw "Legacy shell failed"}
    return
}
if (!(Get-Command cargo -ErrorAction SilentlyContinue) -or !(Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw "Install Rust stable MSVC, C++ Build Tools and Node.js with npm to build the Tauri desktop app."
}
if (!$env:HARMONIA_DIST) {
    $env:HARMONIA_DIST=Join-Path $env:USERPROFILE "Downloads\Harmonia-3.0.4"
}
$dist=[IO.Path]::GetFullPath($env:HARMONIA_DIST)
$env:HARMONIA_DIST=$dist
Invoke-CheckedUv pip install --python "$py" libclang==18.1.1 pyinstaller==6.22.3 pillow==13.0.4
& $py tools\build_native.py
if ($LASTEXITCODE -ne 0) {throw "Native build failed. Check MSVC C++ Build Tools."}
& npm.cmd --prefix frontend ci
if ($LASTEXITCODE -ne 0) {throw "Frontend dependencies failed"}
& npm.cmd --prefix frontend run check
if ($LASTEXITCODE -ne 0) {throw "TypeScript failed"}
& npm.cmd --prefix frontend run build
if ($LASTEXITCODE -ne 0) {throw "Frontend build failed"}
& cargo build --release --locked --manifest-path src-tauri/Cargo.toml
if ($LASTEXITCODE -ne 0) {throw "Tauri build failed"}
& $py tools\build.py --worker
if ($LASTEXITCODE -ne 0) {throw "Worker build failed"}
& $py src-tauri\notices.py "$dist"
if ($LASTEXITCODE -ne 0) {throw "Notice collection failed"}
$target=if ($env:CARGO_TARGET_DIR) {$env:CARGO_TARGET_DIR} else {"src-tauri\target"}
$exe=Join-Path $dist "Harmonia.exe"
Copy-Item -LiteralPath (Join-Path $target "release\Harmonia.exe") -Destination $exe -Force
Copy-Item -LiteralPath "docs\Start here.txt" -Destination $dist -Force
Write-Output $exe
if (!$Build) { & $exe }
