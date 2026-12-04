"""BW architecture layers and their coupled levels."""

from __future__ import annotations

from enum import Enum


class Layer(Enum):
    """A BW architecture layer. Each layer is coupled to exactly one level (1..4)."""

    CORPORATE_MEMORY = 1
    TRANSFORMATION = 2
    PROPAGATION = 3
    REPORTING = 4

    @property
    def level(self) -> int:
        return self.value

    @property
    def i18n_key(self) -> str:
        """Key of the display name in the i18n files."""
        return f"layer.{_KEY_NAMES[self]}"

    @property
    def label(self) -> str:
        """Canonical (language-neutral) name, as used in the requirements and in CSV/Excel files."""
        return _LABELS[self]

    @classmethod
    def from_level(cls, level: int) -> Layer:
        """Return the layer for a level; raises ValueError for levels outside 1..4."""
        return cls(level)

    @classmethod
    def parse(cls, text: str | int | None) -> Layer | None:
        """Parse a layer from user input.

        Accepts a level number ("2", 2), the canonical label ("Transformation Layer"),
        the label without the "Layer" suffix ("Transformation"), the i18n key name
        ("transformation") or the enum name ("TRANSFORMATION"); case-insensitive.
        Returns None for empty input and raises ValueError for anything unrecognised.
        """
        if text is None:
            return None
        if isinstance(text, int) and not isinstance(text, bool):
            return cls.from_level(text)
        norm = _normalize(str(text))
        if not norm:
            return None
        if norm.isdigit():
            return cls.from_level(int(norm))
        layer = _ALIASES.get(norm)
        if layer is None:
            raise ValueError(f"unknown layer: {text!r}")
        return layer


_KEY_NAMES = {
    Layer.CORPORATE_MEMORY: "corporate_memory",
    Layer.TRANSFORMATION: "transformation",
    Layer.PROPAGATION: "propagation",
    Layer.REPORTING: "reporting",
}

_LABELS = {
    Layer.CORPORATE_MEMORY: "Corporate Memory",
    Layer.TRANSFORMATION: "Transformation Layer",
    Layer.PROPAGATION: "Propagation Layer",
    Layer.REPORTING: "Reporting Layer",
}


def _normalize(text: str) -> str:
    return " ".join(text.replace("_", " ").split()).casefold()


def _build_aliases() -> dict[str, Layer]:
    aliases: dict[str, Layer] = {}
    for layer in Layer:
        label = _normalize(_LABELS[layer])
        aliases[label] = layer
        aliases[label.removesuffix(" layer")] = layer
        aliases[_normalize(_KEY_NAMES[layer])] = layer
        aliases[_normalize(layer.name)] = layer
    return aliases


_ALIASES = _build_aliases()
