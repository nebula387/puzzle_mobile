$ErrorActionPreference = 'Stop'

$distro = 'Ubuntu'
$projectWindowsPath = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$projectWindowsPathForWsl = $projectWindowsPath.Replace('\', '/')
$projectWslPath = & wsl.exe -d $distro -- wslpath -a $projectWindowsPathForWsl
if ($LASTEXITCODE -ne 0) {
    throw "Could not access the WSL distro '$distro'."
}

$projectWslPath = $projectWslPath.Trim()
$projectWslPathForBash = $projectWslPath.Replace("'", "'\''")
$bashCommand = @'
set -euo pipefail
source_path='__PROJECT_PATH__'
project_dir="$HOME/mobile_puzzle"
build_venv="$HOME/venvs/puzzle-android"

if ! command -v rsync >/dev/null 2>&1; then
    echo "Install rsync in Ubuntu first: sudo apt install rsync" >&2
    exit 1
fi

mkdir -p "$project_dir" "$HOME/venvs"
rsync -rl --delete \
    --exclude='.git/' \
    --exclude='.buildozer/' \
    --exclude='bin/' \
    --exclude='p4a-recipes/' \
    --exclude='/venv/' \
    --exclude='/venv311/' \
    --exclude='progress.json' \
    --exclude='*.log' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    "$source_path/" "$project_dir/"

if [ ! -x "$build_venv/bin/python" ]; then
    python3 -m venv "$build_venv"
fi

if ! "$build_venv/bin/python" -c 'import buildozer' >/dev/null 2>&1; then
    "$build_venv/bin/python" -m pip install --upgrade pip
    "$build_venv/bin/python" -m pip install buildozer
fi
if ! "$build_venv/bin/python" -c 'import Cython; assert Cython.__version__ == "0.29.36"' >/dev/null 2>&1; then
    "$build_venv/bin/python" -m pip install 'Cython==0.29.36'
fi

source "$build_venv/bin/activate"
cd "$project_dir"
buildozer android debug

apk="$(find "$project_dir/bin" -maxdepth 1 -type f -name '*.apk' -printf '%T@ %p\n' | sort -nr | head -n 1 | cut -d' ' -f2-)"
if [ -z "$apk" ]; then
    echo "Buildozer finished but did not produce an APK in $project_dir/bin." >&2
    exit 1
fi
mkdir -p "$source_path/bin"
cp "$apk" "$source_path/bin/puzzlegame-1.0.apk"
printf 'APK copied to %s/bin/puzzlegame-1.0.apk\n' "$source_path"
'@
$bashCommand = $bashCommand.Replace('__PROJECT_PATH__', $projectWslPathForBash).Replace("`r", '')
$encodedCommand = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($bashCommand))
$bootstrapCommand = "printf '%s' '$encodedCommand' | base64 -d | bash"

& wsl.exe -d $distro -- bash -lc $bootstrapCommand
if ($LASTEXITCODE -ne 0) {
    throw 'Android build failed. See the Buildozer output above.'
}

Write-Host "APK: $projectWindowsPath\bin\puzzlegame-1.0.apk"
