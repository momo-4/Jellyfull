"""Build the Jellyfull executable in one step (cross-platform).

Usage:
    uv run python packaging/build.py

Runs PyInstaller to produce a single windowed executable in dist/ with the
iso639-1.tsv data bundled. PyInstaller does not cross-compile: run this on
each target OS (Windows / Linux / macOS) to get that platform's binary.
On Windows it also embeds the version resource generated from __version__.
"""

import os
import sys

import gen_version  # sibling module in packaging/
import PyInstaller.__main__

from jellyfull import __version__

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IS_WINDOWS = sys.platform == "win32"


def main() -> None:
    # --add-data separator is os.pathsep: ";" on Windows, ":" on Linux/macOS.
    data = [
        os.path.join(ROOT, "src", "jellyfull", name) + os.pathsep + "jellyfull"
        for name in ("iso639-1.tsv", "iso639-3.tsv")
    ]

    args = [
        os.path.join(HERE, "main.py"),
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name",
        "jellyfull",
        "--paths",
        os.path.join(ROOT, "src"),
        *[arg for d in data for arg in ("--add-data", d)],
        "--distpath",
        os.path.join(ROOT, "dist"),
        "--workpath",
        os.path.join(ROOT, "build"),
        "--specpath",
        ROOT,
    ]

    # The version resource is a Windows-only concept.
    if IS_WINDOWS:
        args += ["--version-file", gen_version.generate()]

    print(f"Building Jellyfull {__version__} for {sys.platform}...")
    PyInstaller.__main__.run(args)

    # macOS has no --version-file equivalent; write the version into the
    # app bundle's Info.plist so Finder shows it (single source: __version__).
    if sys.platform == "darwin":
        _set_mac_bundle_version()

    print(f"Done -> {os.path.join(ROOT, 'dist')}")


def _set_mac_bundle_version() -> None:
    import plistlib

    plist_path = os.path.join(ROOT, "dist", "jellyfull.app", "Contents", "Info.plist")
    with open(plist_path, "rb") as f:
        plist = plistlib.load(f)
    plist["CFBundleShortVersionString"] = __version__
    plist["CFBundleVersion"] = __version__
    with open(plist_path, "wb") as f:
        plistlib.dump(plist, f)


if __name__ == "__main__":
    main()
