"""Layer models: selectable sets of BW architecture layers with their coupled levels.

A layer model (e.g. the 4-layer standard, LSA, LSA++) is an ordered list of layers.
The level of a layer is its 1-based position in the model, so layer and level are
always coupled. Models are loaded from resources/layer_models.json; a custom model can
be created from a dict with the same structure (e.g. stored in a project file).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dataflow_creator.resources import resource_dir

# Suffixes stripped from labels to allow short input like "Transformation" or "Reporting".
_LABEL_SUFFIXES = (" layer", " schicht")


@dataclass(frozen=True)
class Layer:
    """One layer of a layer model. ``level`` is its 1-based position in the model."""

    key: str
    level: int
    label_de: str
    label_en: str

    def label(self, language: str) -> str:
        """Display name in the given language ("de" or "en"); falls back to English."""
        return self.label_de if language == "de" else self.label_en


@dataclass(frozen=True)
class LayerModel:
    """An ordered set of layers, selectable per project."""

    id: str
    label_de: str
    label_en: str
    layers: tuple[Layer, ...]
    verified: bool = True
    _aliases: dict[str, Layer] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self.layers:
            raise ValueError(f"layer model {self.id!r} has no layers")
        aliases: dict[str, Layer] = {}
        for layer in self.layers:
            for alias in _layer_aliases(layer):
                other = aliases.setdefault(alias, layer)
                if other is not layer:
                    raise ValueError(
                        f"layer model {self.id!r}: {alias!r} is ambiguous ({other.key}, {layer.key})"
                    )
        object.__setattr__(self, "_aliases", aliases)

    def label(self, language: str) -> str:
        return self.label_de if language == "de" else self.label_en

    @property
    def max_level(self) -> int:
        return len(self.layers)

    def from_level(self, level: int) -> Layer:
        """Return the layer for a level; raises ValueError for levels outside 1..max_level."""
        if not 1 <= level <= len(self.layers):
            raise ValueError(f"level {level} not in 1..{len(self.layers)}")
        return self.layers[level - 1]

    def by_key(self, key: str) -> Layer:
        for layer in self.layers:
            if layer.key == key:
                return layer
        raise KeyError(key)

    def parse(self, text: str | int | None) -> Layer | None:
        """Parse a layer from user input.

        Accepts a level number ("2", 2), the German or English label, the label without a
        "Layer"/"Schicht" suffix, or the key; case-insensitive, "_"/"-" count as spaces.
        Returns None for empty input and raises ValueError for anything unrecognised.
        """
        if text is None:
            return None
        if isinstance(text, int) and not isinstance(text, bool):
            return self.from_level(text)
        norm = _normalize(str(text))
        if not norm:
            return None
        if norm.isdigit():
            return self.from_level(int(norm))
        layer = self._aliases.get(norm)
        if layer is None:
            raise ValueError(f"unknown layer {text!r} in layer model {self.id!r}")
        return layer

    @classmethod
    def from_dict(cls, data: dict) -> LayerModel:
        """Create a model from its JSON form (see resources/layer_models.json)."""
        layers = tuple(
            Layer(key=entry["key"], level=index, label_de=entry["de"], label_en=entry["en"])
            for index, entry in enumerate(data["layers"], start=1)
        )
        return cls(
            id=data["id"],
            label_de=data["de"],
            label_en=data["en"],
            layers=layers,
            verified=bool(data.get("verified", True)),
        )

    def to_dict(self) -> dict:
        """JSON form of the model, the inverse of ``from_dict``."""
        return {
            "id": self.id,
            "de": self.label_de,
            "en": self.label_en,
            "verified": self.verified,
            "layers": [{"key": la.key, "de": la.label_de, "en": la.label_en} for la in self.layers],
        }


class LayerModelCatalog:
    """The predefined layer models to choose from."""

    def __init__(self, data: dict) -> None:
        self._models: dict[str, LayerModel] = {}
        for entry in data["models"]:
            model = LayerModel.from_dict(entry)
            if model.id in self._models:
                raise ValueError(f"duplicate layer model id {model.id!r}")
            self._models[model.id] = model
        self._default_id: str = data["default"]
        if self._default_id not in self._models:
            raise ValueError(f"default layer model {self._default_id!r} not defined")

    @classmethod
    def from_file(cls, path: Path) -> LayerModelCatalog:
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh))

    def models(self) -> list[LayerModel]:
        """All models in file order (e.g. for a selection list in the UI)."""
        return list(self._models.values())

    def get(self, model_id: str) -> LayerModel:
        return self._models[model_id]

    @property
    def default(self) -> LayerModel:
        return self._models[self._default_id]


@lru_cache(maxsize=1)
def default_layer_models() -> LayerModelCatalog:
    """The catalog built from the bundled layer_models.json."""
    return LayerModelCatalog.from_file(resource_dir() / "layer_models.json")


def _normalize(text: str) -> str:
    return " ".join(text.replace("_", " ").replace("-", " ").split()).casefold()


def _layer_aliases(layer: Layer) -> set[str]:
    aliases = {_normalize(layer.key)}
    for label in (layer.label_de, layer.label_en):
        norm = _normalize(label)
        aliases.add(norm)
        for suffix in _LABEL_SUFFIXES:
            if norm.endswith(suffix) and len(norm) > len(suffix):
                aliases.add(norm.removesuffix(suffix))
    return aliases
