"""Tests for layer models and the layer/level coupling."""

import pytest

from dataflow_creator.model import LayerModel, LayerModelCatalog, default_layer_models

MODEL = {
    "id": "test",
    "de": "Test",
    "en": "Test",
    "layers": [
        {"key": "corporate_memory", "de": "Corporate Memory", "en": "Corporate Memory"},
        {"key": "transformation", "de": "Transformationsschicht", "en": "Transformation Layer"},
        {"key": "reporting", "de": "Reporting Layer", "en": "Reporting Layer"},
    ],
}


@pytest.fixture
def model() -> LayerModel:
    return LayerModel.from_dict(MODEL)


def test_level_is_position(model):
    assert [layer.level for layer in model.layers] == [1, 2, 3]
    assert model.max_level == 3
    assert model.from_level(2).key == "transformation"
    assert model.by_key("reporting").level == 3
    with pytest.raises(ValueError):
        model.from_level(4)
    with pytest.raises(ValueError):
        model.from_level(0)


@pytest.mark.parametrize(
    "text, key",
    [
        ("Corporate Memory", "corporate_memory"),
        ("transformation layer", "transformation"),
        ("Transformation", "transformation"),
        ("Transformationsschicht", "transformation"),
        ("  TRANSFORMATION_LAYER ", "transformation"),
        ("corporate-memory", "corporate_memory"),
        ("reporting", "reporting"),
        ("3", "reporting"),
        (2, "transformation"),
    ],
)
def test_parse(model, text, key):
    assert model.parse(text).key == key


@pytest.mark.parametrize("text", ["", "  ", None])
def test_parse_empty(model, text):
    assert model.parse(text) is None


@pytest.mark.parametrize("text", ["Inbound", "0", "7"])
def test_parse_invalid(model, text):
    with pytest.raises(ValueError):
        model.parse(text)


def test_labels(model):
    layer = model.from_level(2)
    assert layer.label("de") == "Transformationsschicht"
    assert layer.label("en") == "Transformation Layer"


def test_dict_round_trip(model):
    assert LayerModel.from_dict(model.to_dict()) == model


def test_invalid_models_are_rejected():
    with pytest.raises(ValueError):
        LayerModel.from_dict({**MODEL, "layers": []})
    ambiguous = [
        {"key": "a", "de": "Reporting", "en": "Reporting"},
        {"key": "b", "de": "Reporting Layer", "en": "Reporting Layer"},
    ]
    with pytest.raises(ValueError):
        LayerModel.from_dict({**MODEL, "layers": ambiguous})


def test_catalog():
    catalog = LayerModelCatalog({"default": "test", "models": [MODEL]})
    assert catalog.default.id == "test"
    assert [m.id for m in catalog.models()] == ["test"]
    with pytest.raises(ValueError):
        LayerModelCatalog({"default": "test", "models": [MODEL, MODEL]})
    with pytest.raises(ValueError):
        LayerModelCatalog({"default": "missing", "models": [MODEL]})


def test_bundled_models():
    catalog = default_layer_models()
    standard = catalog.default
    assert standard.id == "standard"
    assert standard.verified
    assert [la.label_en for la in standard.layers] == [
        "Staging Layer",
        "Harmonization Layer",
        "Transformation Layer",
        "Propagation Layer",
        "Reporting Layer",
    ]
    assert {m.id for m in catalog.models()} >= {"standard", "lsa_plus_plus", "lsa"}
    for model in catalog.models():
        assert model.label_de and model.label_en
        assert all(la.label_de and la.label_en for la in model.layers)
