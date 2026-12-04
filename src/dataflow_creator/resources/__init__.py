"""Access to bundled resources (icons, TLOGO mapping), also inside a PyInstaller bundle."""

from __future__ import annotations

import sys
from pathlib import Path


def resource_dir() -> Path:
    """Return the resources folder, both from source and from a frozen PyInstaller build."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "dataflow_creator" / "resources"
    return Path(__file__).resolve().parent


def icon_path(tlogo: str, subtype: str | None = None) -> Path:
    """Resolve the icon for a BW object type: tlogo+subtype, then tlogo only, then default."""
    # Imported here to avoid a cycle: the model loads its mapping via resource_dir().
    from dataflow_creator.model.object_types import default_catalog

    catalog = default_catalog()
    return catalog.icon_path(catalog.resolve(tlogo, subtype))
