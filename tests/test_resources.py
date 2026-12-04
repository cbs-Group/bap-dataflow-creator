"""Basic checks for icon resolution and the TLOGO mapping."""

import json

from dataflow_creator.resources import icon_path, resource_dir


def test_every_mapped_icon_exists():
    data = json.loads((resource_dir() / "tlogo_icons.json").read_text(encoding="utf-8"))
    for entry in data["types"]:
        assert (resource_dir() / "icons" / entry["icon"]).is_file(), entry


def test_subtype_resolution():
    assert icon_path("IOBJ", "KYF").name == "bwmeasure.svg"
    assert icon_path("iobj").name == "bwiobject.svg"
    assert icon_path("LSYS", "ODP").name == "src_system_odp.svg"


def test_unknown_tlogo_falls_back_to_default():
    assert icon_path("XXXX").name == "src_system.svg"
