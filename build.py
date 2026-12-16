"""
Build PyMonitor.exe from source.

Run it with the Python of the project's virtual environment (build.bat does
this for you, and creates .venv first if it is missing):

    .venv\\Scripts\\python build.py                 install dependencies, then build
    .venv\\Scripts\\python build.py --skip-install  build with what is installed

The app is packaged with `flet pack` (PyInstaller), which also bundles the Flet
desktop client, so the exe works offline on any Windows PC. Everything is
configured in pyproject.toml. When done, PyMonitor.exe is in the project folder,
dist/ is left empty and the build/ work folder is removed.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args):
    print(">", " ".join(str(a) for a in args), flush=True)
    subprocess.check_call([str(a) for a in args], cwd=ROOT)


def load_pyproject():
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10
        import tomli as tomllib
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)


def main():
    parser = argparse.ArgumentParser(description="Build PyMonitor.exe")
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="don't install/update the dependencies from pyproject.toml first",
    )
    options = parser.parse_args()

    if sys.platform != "win32":
        sys.exit("PyMonitor is a Windows app; build it on Windows.")

    if sys.prefix == sys.base_prefix:
        print("Note: not running in a virtual environment. "
              "Dependencies will be installed into this Python.\n")

    if not options.skip_install:
        run(sys.executable, "-m", "pip", "install", "--upgrade", "pip")
        run(sys.executable, "-m", "pip", "install", "-e", ".[build]")

    config = load_pyproject()
    project = config["project"]
    flet_meta = config.get("tool", {}).get("flet", {})
    build = config["tool"]["pymonitor"]["build"]

    name = build["exe-name"]
    version = project["version"]
    file_version = ".".join((version.split(".") + ["0"] * 4)[:4])
    dist_dir = ROOT / "dist"
    work_dir = ROOT / "build"

    command = [
        sys.executable, "-m", "flet_cli.cli", "pack", ROOT / build["script"],
        "--name", name,
        "--icon", ROOT / build["icon"],
        "--product-name", flet_meta.get("product", name),
        "--file-description", project.get("description", name),
        "--product-version", version,
        "--file-version", file_version,
        "--company-name", flet_meta.get("company", ""),
        "--copyright", flet_meta.get("copyright", ""),
        "--distpath", "dist",
        "--yes",  # start from scratch: wipe build/ and dist/ without asking
    ]
    for data in build.get("data", []):
        command += ["--add-data", f"{ROOT / data}{os.pathsep}."]

    # Raw PyInstaller options go after "--".
    command += ["--", "--specpath", work_dir, "--workpath", work_dir]
    for module in build.get("exclude-modules", []):
        command += ["--exclude-module", module]

    run(*command)

    built = dist_dir / f"{name}.exe"
    if not built.is_file():
        sys.exit(f"Build failed: {built} was not created.")

    target = ROOT / f"{name}.exe"
    try:
        shutil.move(built, target)
    except PermissionError:
        sys.exit(f"Could not replace {target}: close PyMonitor if it is running and try again.")

    # Leave dist/ empty and remove the intermediate build files.
    for item in dist_dir.iterdir():
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.rmtree(work_dir, ignore_errors=True)

    size_mb = target.stat().st_size / (1024 * 1024)
    print(f"\nDone: {target} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
