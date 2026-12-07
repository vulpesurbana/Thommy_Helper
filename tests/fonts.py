"""Find the DejaVu fonts used by the tests, on any distribution (incl. NixOS)."""

import os
import shutil
import subprocess
from functools import cache
from pathlib import Path

_FALLBACK_DIRS = [
    "/usr/share/fonts/truetype/dejavu",           # Debian/Ubuntu
    "/usr/share/fonts/dejavu",                    # Fedora/Arch
    "/run/current-system/sw/share/X11/fonts",     # NixOS (fonts.fontDir.enable)
]


@cache
def font(file_name: str) -> str:
    """Path of e.g. ``DejaVuSansMono.ttf``. ``THOMMY_FONT_DIR`` overrides the search."""
    dirs = [os.environ["THOMMY_FONT_DIR"]] if os.environ.get("THOMMY_FONT_DIR") else []
    dirs += _FALLBACK_DIRS
    for d in dirs:
        if (p := Path(d) / file_name).exists():
            return str(p)
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", "--format", "%{file}\n"], capture_output=True, text=True)
        for line in out.stdout.splitlines():
            if Path(line).name == file_name:
                return line
    raise FileNotFoundError(f"{file_name} not found; install the DejaVu fonts or set THOMMY_FONT_DIR")
