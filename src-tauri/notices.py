"""Collect the notices for the Windows host and the shipped browser assets."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HOST = Path(__file__).resolve().parent
ROOT = HOST.parent
UI = ROOT / "frontend"
PACKAGES = ("@hugeicons/core-free-icons", "@hugeicons/react", "@ui-sdk/core", "@ui-sdk/react",
            "react", "react-dom", "scheduler", "tailwindcss", "three")
LICENSES = ("license", "licence", "notice", "copyright", "unlicense", "copying")


def tauri(out):
    meta = subprocess.check_output(
        ["cargo", "metadata", "--format-version", "1", "--locked", "--offline",
         "--filter-platform", "x86_64-pc-windows-msvc"], cwd=HOST)
    with ZipFile(out / "TauriNotices.zip", "w", ZIP_DEFLATED, strict_timestamps=False) as archive:
        entries = []
        for pkg in json.loads(meta)["packages"]:
            if not pkg["source"]:
                continue
            name, version = pkg["name"], pkg["version"]
            key = f"{name}-{version}"
            entries.append(f"{key}  {pkg['license']}  https://crates.io/api/v1/crates/{name}/{version}/download")
            folder = Path(pkg["manifest_path"]).parent
            files = [p for p in folder.rglob("*") if p.is_file() and p.name.lower().startswith(LICENSES)]
            if not files:
                # Some crates put the license in the upstream repository only.
                folder = HOST / "upstream" / key
                files = list(folder.glob("*"))
            if not files:
                raise RuntimeError(f"Missing license for {key}")
            for path in files:
                archive.write(path, key + "/" + path.relative_to(folder).as_posix())
        archive.writestr("Sources.txt", "Harmonia desktop host dependencies and unmodified sources\n\n" +
                         "\n".join(entries) + "\n")


def frontend(out):
    lock = json.loads((UI / "package-lock.json").read_text(encoding="utf8"))["packages"]
    with ZipFile(out / "FrontendNotices.zip", "w", ZIP_DEFLATED, strict_timestamps=False) as archive:
        entries = []
        for name in PACKAGES:
            package = lock["node_modules/" + name]
            folder = UI / "node_modules" / name
            entries.append(f"{name} {package['version']}  {package['license']}  {package['resolved']}")
            files = [p for p in folder.iterdir() if p.is_file() and p.name.lower().startswith(LICENSES)]
            if not files:
                raise RuntimeError(f"Missing license for {name}")
            for path in files:
                archive.write(path, name + "/" + path.name)
        archive.write(ROOT / "licenses" / "Liquid-Glass-MIT.txt", "Liquid-Glass-MIT.txt")
        entries.append("Liquid Glass  MIT  https://github.com/bilalgursen/liquid-glass")
        archive.writestr("Sources.txt", "\n".join(entries) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    tauri(out)
    frontend(out)

