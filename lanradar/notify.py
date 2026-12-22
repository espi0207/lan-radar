"""Un aviso de escritorio con lo que trae cada sistema, sin instalar nada.

El texto lleva nombres que se ponen los propios aparatos, así que nunca se mete dentro de
una orden: va como argumento aparte.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

# osascript recibe el texto en argv: si se escribiera dentro del guion, unas comillas en el
# nombre de un aparato podrían ejecutar AppleScript.
APPLESCRIPT = "on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run"


def command(title: str, text: str) -> list[str] | None:
    if sys.platform == "darwin":
        return ["osascript", "-e", APPLESCRIPT, title, text]
    if sys.platform != "win32" and shutil.which("notify-send"):
        # GNOME y otros entienden etiquetas en el texto: se escapan
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return ["notify-send", "--app-name=lan-radar", "--icon=network-wireless", "--", title, safe]
    return None  # en Windows, por ahora, solo sale en la terminal


def send(title: str, text: str) -> bool:
    args = command(title, text)
    if args is None:
        return False
    try:
        return subprocess.run(args, capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
