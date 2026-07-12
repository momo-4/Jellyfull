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
    data = os.path.join(ROOT, "src", "jellyfull", "iso639-1.tsv") + os.pathsep + "jellyfull"

    args = [
        os.path.join(HERE, "main.py"),
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name", "jellyfull",
        "--paths", os.path.join(ROOT, "src"),
        "--add-data", data,
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", os.path.join(ROOT, "build"),
        "--specpath", ROOT,
    ]

    # The version resource is a Windows-only concept.
    if IS_WINDOWS:
        args += ["--version-file", gen_version.generate()]

    print(f"Building Jellyfull {__version__} for {sys.platform}...")
    PyInstaller.__main__.run(args)
    print(f"Done -> {os.path.join(ROOT, 'dist')}")


if __name__ == "__main__":
    main()
