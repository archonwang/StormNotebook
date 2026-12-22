"""Locate source files and the flat program directory used by Windows updates."""
from pathlib import Path

CODE = Path(__file__).resolve().parent
if (CODE / 'portable.flag').is_file():
    BASE = WEB = OBS = RESOURCES = CODE
    OVERLAY = CODE / 'Overlay.exe'
else:
    BASE = CODE.parents[1]
    WEB = BASE / 'src/web'
    OBS = WEB / 'obs'
    RESOURCES = BASE / 'src/resources'
    OVERLAY = BASE / 'vendor/Overlay.exe'
