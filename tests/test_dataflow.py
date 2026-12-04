"""Tests for building and validating a data flow from input rows."""

from dataflow_creator.model import Dataflow, FlowRow, IssueCode, Layer, Severity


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


def codes(flow: Dataflow) -> list[IssueCode]:
    return [i.code for i in flow.issues]


def test_build_graph_with_shared_nodes():
    flow = Dataflow.build(
        [
            row("2LIS_11_VAITM", "RSDS", "ZSD_A01", "ADSO", level="1", source_description="Sales items"),
            row("2LIS_11_VAHDR", "RSDS", "ZSD_A01", "ADSO", layer="Corporate Memory"),
            row("zsd_a01", "ADSO", "ZSD_O01", "ADSO", layer="Propagation Layer", comment="delta"),
            row("ZSD_O01", "ADSO", "ZSD_C01", "HCPR", level="4"),
        ]
    )
    assert flow.issues == []
    assert list(flow.objects) == ["2lis_11_vaitm", "zsd_a01", "2lis_11_vahdr", "zsd_o01", "zsd_c01"]
    assert flow.objects["zsd_a01"].name == "ZSD_A01"  # first spelling wins
    assert flow.objects["2lis_11_vaitm"].description == "Sales items"
    assert flow.objects["2lis_11_vaitm"].level is None  # pure source
    assert flow.objects["zsd_a01"].level is Layer.CORPORATE_MEMORY
    assert flow.objects["zsd_c01"].level is Layer.REPORTING
    assert flow.objects["zsd_c01"].type.icon == "bwhcpr.svg"
    assert flow.predecessors("zsd_a01") == ["2lis_11_vaitm", "2lis_11_vahdr"]
    assert flow.successors("zsd_a01") == ["zsd_o01"]
    assert flow.connections[2].comment == "delta"
    assert flow.connections[2].layer is Layer.PROPAGATION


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
            row("A", "RSDS", "B", "ADSO", layer="Staging"),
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
    assert all(i.severity is Severity.ERROR for i in flow.issues)
    assert flow.connections == []


def test_matching_layer_and_level_are_accepted():
    flow = Dataflow.build([row("A", "RSDS", "B", "ADSO", layer="Transformation Layer", level="2")])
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
    b = flow.objects["b"]
    assert (b.type.tlogo, b.description, b.level) == ("ADSO", "First", Layer.CORPORATE_MEMORY)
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
