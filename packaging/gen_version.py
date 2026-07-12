"""Generate a Windows version-resource file from the package __version__.

Windows-only metadata (shown in the exe's Properties -> Details). Kept as a
single source of truth: the version comes from src/jellyfull/__init__.py.
"""

import os

from jellyfull import __version__

_TEMPLATE = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({vers}),
    prodvers=({vers}),
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'momo'),
        StringStruct('FileDescription', 'Jellyfull - Jellyfin 媒体元数据刮削工具'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('ProductName', 'Jellyfull'),
        StringStruct('ProductVersion', '{version}'),
        StringStruct('LegalCopyright', 'GPL-3.0-or-later'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def generate() -> str:
    """Write version_info.txt next to this file; return its path."""
    vers = ",".join((__version__.split(".") + ["0", "0", "0", "0"])[:4])
    out = os.path.join(os.path.dirname(__file__), "version_info.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(_TEMPLATE.format(vers=vers, version=__version__))
    return out


if __name__ == "__main__":
    print(f"wrote {generate()} (version {__version__})")
