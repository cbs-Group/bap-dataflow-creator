"""Tests for building and validating a data flow from input rows."""

from dataflow_creator.model import Dataflow, FlowRow, IssueCode, LayerModel, Severity, default_layer_models


def row(src, src_tlogo, tgt, tgt_tlogo, layer="", level="", **kw) -> FlowRow:
    return FlowRow(
        source_name=src,
        source_tlogo=src_tlogo,
        target_name=tgt,
        target_tlogo=tgt_tlogo,
        layer=layer,
        level=level,
        **kw,
    )


STANDARD = default_layer_models().get("standard")


def codes(flow: Dataflow) -> list[IssueCode]:
    return [i.code for i in flow.issues]


def test_build_graph_with_shared_nodes():
    flow = Dataflow.build(
        [
            row("2LIS_11_VAITM", "RSDS", "ZSD_A01", "ADSO", level="1", source_description="Sales items"),
            row("2LIS_11_VAHDR", "RSDS", "ZSD_A01", "ADSO", layer="Staging Layer"),
            row("zsd_a01", "ADSO", "ZSD_O01", "ADSO", layer="Propagation", comment="delta"),
            row("ZSD_O01", "ADSO", "ZSD_C01", "HCPR", level="5"),
        ]
    )
    assert flow.issues == []
    assert list(flow.objects) == ["2lis_11_vaitm", "zsd_a01", "2lis_11_vahdr", "zsd_o01", "zsd_c01"]
    assert flow.objects["zsd_a01"].name == "ZSD_A01"  # first spelling wins
    assert flow.objects["2lis_11_vaitm"].description == "Sales items"
    assert flow.objects["2lis_11_vaitm"].layer is None  # pure source
    assert flow.objects["zsd_a01"].layer.key == "staging"
    assert flow.objects["zsd_c01"].layer.key == "reporting"
    assert flow.objects["zsd_c01"].type.icon == "bwhcpr.svg"
    assert flow.predecessors("zsd_a01") == ["2lis_11_vaitm", "2lis_11_vahdr"]
    assert flow.successors("zsd_a01") == ["zsd_o01"]
    assert flow.connections[2].comment == "delta"
    assert flow.connections[2].layer.key == "propagation"
    assert flow.layer_model is STANDARD


def test_empty_rows_are_skipped():
    flow = Dataflow.build([FlowRow(), FlowRow(comment="   "), row("A", "RSDS", "B", "ADSO", level="1")])
    assert flow.issues == []
    assert len(flow.connections) == 1
    assert flow.connections[0].row == 2


def test_missing_fields_are_errors_and_row_is_dropped():
    flow = Dataflow.build([FlowRow(source_name="A", comment="x")])
    missing = {i.field for i in flow.issues if i.code is IssueCode.MISSING_FIELD}
    assert missing == {"source_tlogo", "target_name", "target_tlogo", "layer"}
    assert flow.has_errors
    assert flow.objects == {} and flow.connections == []


def test_invalid_layer_and_level():
    flow = Dataflow.build(
        [
            row("A", "RSDS", "B", "ADSO", layer="Inbound"),
            row("A", "RSDS", "B", "ADSO", level="9"),
            row("A", "RSDS", "B", "ADSO", level="x"),
            row("A", "RSDS", "B", "ADSO", layer="Reporting Layer", level="2"),
        ]
    )
    assert codes(flow) == [
        IssueCode.INVALID_LAYER,
        IssueCode.INVALID_LEVEL,
        IssueCode.INVALID_LEVEL,
        IssueCode.LAYER_LEVEL_MISMATCH,
    ]
    assert [i.row for i in flow.issues] == [0, 1, 2, 3]
    assert flow.issues[1].params == {"value": "9", "max": "5"}
    assert all(i.severity is Severity.ERROR for i in flow.issues)
    assert flow.connections == []


def test_matching_layer_and_level_are_accepted():
    flow = Dataflow.build([row("A", "RSDS", "B", "ADSO", layer="Transformation Layer", level="3")])
    assert flow.issues == []


def test_unknown_tlogo_is_warning_with_default_icon():
    flow = Dataflow.build([row("A", "XXXX", "B", "IOBJ/ABC", level="1")])
    assert codes(flow) == [IssueCode.UNKNOWN_TLOGO, IssueCode.UNKNOWN_SUBTYPE]
    assert [i.field for i in flow.issues] == ["source_tlogo", "target_tlogo"]
    assert not flow.has_errors
    assert flow.objects["a"].type.icon == "src_system.svg"
    assert flow.objects["b"].type.icon == "bwiobject.svg"


def test_subtype_in_tlogo_field():
    flow = Dataflow.build([row("0AMOUNT", "IOBJ/KYF", "ZSD_A01", "ADSO", level="1")])
    assert flow.objects["0amount"].type.icon == "bwmeasure.svg"


def test_duplicate_connection_and_self_loop():
    flow = Dataflow.build(
        [
            row("A", "ADSO", "B", "ADSO", level="2"),
            row("a", "ADSO", "b", "ADSO", level="2"),
            row("C", "ADSO", "C", "ADSO", level="2"),
        ]
    )
    assert codes(flow) == [IssueCode.DUPLICATE_CONNECTION, IssueCode.SELF_LOOP]
    assert flow.issues[0].params == {"source": "A", "target": "B", "first_row": "1"}
    assert len(flow.connections) == 2


def test_conflicting_attributes_keep_first_value():
    flow = Dataflow.build(
        [
            row("A", "RSDS", "B", "ADSO", level="1", target_description="First"),
            row("B", "CUBE", "C", "ADSO", level="2", source_description="Second"),
            row("X", "RSDS", "B", "ADSO", level="3"),
        ]
    )
    assert codes(flow) == [
        IssueCode.CONFLICTING_TYPE,
        IssueCode.CONFLICTING_DESCRIPTION,
        IssueCode.CONFLICTING_LEVEL,
    ]
    assert [i.field for i in flow.issues] == ["source_tlogo", "source_description", "layer"]
    assert flow.issues[2].params == {"name": "B", "first": "1", "other": "3"}
    b = flow.objects["b"]
    assert (b.type.tlogo, b.description, b.layer.level) == ("ADSO", "First", 1)
    assert len(flow.connections) == 3


def test_description_filled_later_is_not_a_conflict():
    flow = Dataflow.build(
        [
            row("A", "RSDS", "B", "ADSO", level="1"),
            row("B", "ADSO", "C", "ADSO", level="2", source_description="Later"),
        ]
    )
    assert flow.issues == []
    assert flow.objects["b"].description == "Later"


def test_issues_for_row():
    flow = Dataflow.build([row("A", "RSDS", "B", "ADSO", level="1"), row("A", "ZZZZ", "", "ADSO", level="1")])
    assert flow.issues_for_row(0) == []
    assert {i.code for i in flow.issues_for_row(1)} == {IssueCode.MISSING_FIELD}


def test_other_layer_model():
    model = LayerModel.from_dict(
        {
            "id": "two",
            "de": "Zwei",
            "en": "Two",
            "layers": [
                {"key": "inbound", "de": "Eingang", "en": "Inbound"},
                {"key": "mart", "de": "Data Mart", "en": "Data Mart"},
            ],
        }
    )
    flow = Dataflow.build(
        [
            row("A", "RSDS", "B", "ADSO", layer="Eingang"),
            row("B", "ADSO", "C", "HCPR", level="2"),
            row("C", "HCPR", "D", "ELEM", level="3"),
            row("C", "HCPR", "E", "ELEM", layer="Reporting Layer"),
        ],
        layer_model=model,
    )
    assert flow.layer_model is model
    assert flow.objects["b"].layer.key == "inbound"
    assert flow.objects["c"].layer.key == "mart"
    assert codes(flow) == [IssueCode.INVALID_LEVEL, IssueCode.INVALID_LAYER]
    assert flow.issues[0].params["max"] == "2"
