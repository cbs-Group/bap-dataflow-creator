"""Tests for TLOGO resolution via the object type catalog."""

import pytest

from dataflow_creator.model import ObjectTypeCatalog, default_catalog, parse_type_code

MAPPING = {
    "default": "default.svg",
    "types": [
        {"tlogo": "IOBJ", "icon": "iobj.svg", "de": "InfoObjekt", "en": "InfoObject", "verified": True},
        {"tlogo": "IOBJ", "subtype": "KYF", "icon": "kyf.svg", "de": "Kennzahl", "en": "Key Figure"},
    ],
}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("IOBJ", ("IOBJ", None)),
        (" iobj/kyf ", ("IOBJ", "KYF")),
        ("LSYS:ODP", ("LSYS", "ODP")),
        ("IOBJ/", ("IOBJ", None)),
        ("", ("", None)),
        (None, ("", None)),
    ],
)
def test_parse_type_code(text, expected):
    assert parse_type_code(text) == expected


def test_resolve_order():
    catalog = ObjectTypeCatalog(MAPPING)
    exact = catalog.resolve("IOBJ", "KYF")
    assert (exact.icon, exact.subtype, exact.known, exact.subtype_matched) == ("kyf.svg", "KYF", True, True)
    assert exact.verified is False  # missing flag counts as unverified

    fallback = catalog.resolve("iobj/xyz")
    assert (fallback.icon, fallback.subtype, fallback.known) == ("iobj.svg", "XYZ", True)
    assert fallback.subtype_matched is False

    unknown = catalog.resolve("ZZZZ")
    assert (unknown.icon, unknown.known, unknown.label("de")) == ("default.svg", False, "ZZZZ")


def test_labels_and_code():
    obj_type = ObjectTypeCatalog(MAPPING).resolve("IOBJ/KYF")
    assert obj_type.label("de") == "Kennzahl"
    assert obj_type.label("en") == "Key Figure"
    assert obj_type.code == "IOBJ/KYF"


def test_duplicate_mapping_rejected():
    mapping = {"default": "d.svg", "types": MAPPING["types"] + [MAPPING["types"][0]]}
    with pytest.raises(ValueError):
        ObjectTypeCatalog(mapping)


def test_bundled_catalog():
    catalog = default_catalog()
    types = catalog.types()
    assert len(types) >= 40
    for obj_type in types:
        assert catalog.icon_path(obj_type).is_file(), obj_type
        assert obj_type.label_de and obj_type.label_en
    assert catalog.resolve("RSDS").icon == "data_source.svg"
    assert catalog.icon_path(catalog.resolve("unknown")).is_file()
