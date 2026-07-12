"""Generate a Windows version-resource file from the package __version__."""

import os

from jellyfull import __version__

parts = (__version__.split(".") + ["0", "0", "0", "0"])[:4]
vers = ",".join(parts)

template = f"""VSVersionInfo(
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
        StringStruct('FileVersion', '{__version__}'),
        StringStruct('ProductName', 'Jellyfull'),
        StringStruct('ProductVersion', '{__version__}'),
        StringStruct('LegalCopyright', 'GPL-3.0-or-later'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""

out = os.path.join(os.path.dirname(__file__), "version_info.txt")
with open(out, "w", encoding="utf-8") as f:
    f.write(template)
print(f"wrote {out} (version {__version__})")
