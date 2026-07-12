"""Build the Jellyfull Windows exe in one step.

Usage:
    uv run python packaging/build.py

Generates the Windows version resource, then runs PyInstaller to produce a
single windowed exe at dist/jellyfull.exe with the iso639-1.tsv data bundled.
"""

import os

import gen_version  # sibling module in packaging/
import PyInstaller.__main__

from jellyfull import __version__

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main() -> None:
    version_file = gen_version.generate()
    # PyInstaller wants "source;dest" on Windows (";" separator).
    data = os.path.join(ROOT, "src", "jellyfull", "iso639-1.tsv") + ";jellyfull"

    print(f"Building Jellyfull {__version__} exe...")
    PyInstaller.__main__.run(
        [
            os.path.join(HERE, "main.py"),
            "--noconfirm",
            "--onefile",
            "--windowed",
            "--name",
            "jellyfull",
            "--paths",
            os.path.join(ROOT, "src"),
            "--version-file",
            version_file,
            "--add-data",
            data,
            "--distpath",
            os.path.join(ROOT, "dist"),
            "--workpath",
            os.path.join(ROOT, "build"),
            "--specpath",
            ROOT,
        ]
    )
    print(f"Done -> {os.path.join(ROOT, 'dist', 'jellyfull.exe')}")


if __name__ == "__main__":
    main()
