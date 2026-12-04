"""Consistency checks for the i18n files."""

import json
import re
import string
from dataclasses import fields
from pathlib import Path

import pytest

from dataflow_creator.model import FlowRow, IssueCode, Layer

I18N_DIR = Path(__file__).resolve().parents[1] / "src" / "dataflow_creator" / "i18n"
LANGUAGES = ["de", "en"]


def load(lang: str) -> dict[str, str]:
    return json.loads((I18N_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_languages_have_same_keys():
    assert load("de").keys() == load("en").keys()


@pytest.mark.parametrize("lang", LANGUAGES)
def test_model_keys_are_translated(lang):
    texts = load(lang)
    expected = {layer.i18n_key for layer in Layer}
    expected |= {code.i18n_key for code in IssueCode}
    expected |= {f"field.{f.name}" for f in fields(FlowRow)}
    assert expected <= texts.keys()


def test_placeholders_match_between_languages():
    de, en = load("de"), load("en")
    for key in de:
        assert placeholders(de[key]) == placeholders(en[key]), key
        assert not re.search(r"\{\s*\}", de[key]), key
