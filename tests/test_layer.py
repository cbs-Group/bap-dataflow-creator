"""Tests for layers and the layer/level coupling."""

import pytest

from dataflow_creator.model import Layer


def test_level_coupling():
    assert [layer.level for layer in Layer] == [1, 2, 3, 4]
    assert Layer.from_level(3) is Layer.PROPAGATION
    with pytest.raises(ValueError):
        Layer.from_level(5)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Corporate Memory", Layer.CORPORATE_MEMORY),
        ("transformation layer", Layer.TRANSFORMATION),
        ("Transformation", Layer.TRANSFORMATION),
        ("  PROPAGATION_LAYER ", Layer.PROPAGATION),
        ("reporting", Layer.REPORTING),
        ("4", Layer.REPORTING),
        (2, Layer.TRANSFORMATION),
        ("", None),
        (None, None),
    ],
)
def test_parse(text, expected):
    assert Layer.parse(text) is expected


@pytest.mark.parametrize("text", ["Staging", "0", "7"])
def test_parse_invalid(text):
    with pytest.raises(ValueError):
        Layer.parse(text)


def test_i18n_key():
    assert Layer.CORPORATE_MEMORY.i18n_key == "layer.corporate_memory"
