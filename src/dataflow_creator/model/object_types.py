"""BW object types (TLOGO) and their icons, loaded from resources/tlogo_icons.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dataflow_creator.resources import resource_dir

# Separators allowed between TLOGO and subtype in a single input field, e.g. "IOBJ/KYF".
_SUBTYPE_SEPARATORS = ("/", ":")


@dataclass(frozen=True)
class ObjectType:
    """A resolved BW object type.

    ``known`` is False if the TLOGO is not in the mapping (the default icon is used then).
    ``subtype_matched`` is False if a subtype was given but has no own entry, so the plain
    TLOGO entry was used instead.
    """

    tlogo: str
    subtype: str | None
    icon: str
    label_de: str
    label_en: str
    verified: bool
    known: bool
    subtype_matched: bool = True

    def label(self, language: str) -> str:
        """Display name of the type in the given language ("de" or "en"); falls back to English."""
        return self.label_de if language == "de" else self.label_en

    @property
    def code(self) -> str:
        """TLOGO including subtype in input notation, e.g. "IOBJ/KYF"."""
        return f"{self.tlogo}/{self.subtype}" if self.subtype else self.tlogo


def parse_type_code(text: str | None) -> tuple[str, str | None]:
    """Split a type code like "IOBJ/KYF" or "LSYS:ODP" into (tlogo, subtype), upper-cased."""
    text = (text or "").strip()
    for sep in _SUBTYPE_SEPARATORS:
        if sep in text:
            tlogo, subtype = text.split(sep, 1)
            return tlogo.strip().upper(), subtype.strip().upper() or None
    return text.upper(), None


class ObjectTypeCatalog:
    """Lookup of BW object types by TLOGO and optional subtype."""

    def __init__(self, mapping: dict, icon_dir: Path | None = None) -> None:
        self._default_icon: str = mapping["default"]
        self._icon_dir = icon_dir
        self._entries: dict[tuple[str, str | None], dict] = {}
        for entry in mapping["types"]:
            key = (entry["tlogo"].upper(), (entry.get("subtype") or "").upper() or None)
            if key in self._entries:
                raise ValueError(f"duplicate TLOGO mapping: {key}")
            self._entries[key] = entry

    @classmethod
    def from_file(cls, path: Path) -> ObjectTypeCatalog:
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh), icon_dir=path.parent / "icons")

    def types(self) -> list[ObjectType]:
        """All mapped types in file order (e.g. for a selection list in the UI)."""
        return [self._make(entry, known=True) for entry in self._entries.values()]

    def resolve(self, tlogo: str | None, subtype: str | None = None) -> ObjectType:
        """Resolve a type: first tlogo+subtype, then tlogo only, otherwise the default icon.

        If ``subtype`` is None, ``tlogo`` may contain the subtype in input notation ("IOBJ/KYF").
        """
        if subtype is None:
            tlogo, subtype = parse_type_code(tlogo)
        else:
            tlogo = (tlogo or "").strip().upper()
            subtype = subtype.strip().upper() or None

        if subtype and (entry := self._entries.get((tlogo, subtype))):
            return self._make(entry, known=True)
        if entry := self._entries.get((tlogo, None)):
            return self._make(entry, known=True, subtype=subtype, subtype_matched=subtype is None)
        return ObjectType(
            tlogo=tlogo,
            subtype=subtype,
            icon=self._default_icon,
            label_de=tlogo,
            label_en=tlogo,
            verified=False,
            known=False,
            subtype_matched=subtype is None,
        )

    def icon_path(self, obj_type: ObjectType) -> Path:
        """Absolute path of the icon file of a resolved type."""
        icon_dir = self._icon_dir or resource_dir() / "icons"
        return icon_dir / obj_type.icon

    @staticmethod
    def _make(
        entry: dict, *, known: bool, subtype: str | None = None, subtype_matched: bool = True
    ) -> ObjectType:
        return ObjectType(
            tlogo=entry["tlogo"].upper(),
            subtype=(entry.get("subtype") or "").upper() or subtype,
            icon=entry["icon"],
            label_de=entry["de"],
            label_en=entry["en"],
            verified=bool(entry.get("verified", False)),
            known=known,
            subtype_matched=subtype_matched,
        )


@lru_cache(maxsize=1)
def default_catalog() -> ObjectTypeCatalog:
    """The catalog built from the bundled tlogo_icons.json."""
    return ObjectTypeCatalog.from_file(resource_dir() / "tlogo_icons.json")
