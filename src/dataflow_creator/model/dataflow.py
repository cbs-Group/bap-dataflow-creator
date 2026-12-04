"""Data flow model: input rows (source -> target) and the graph built from them."""

from __future__ import annotations

from dataclasses import dataclass, field, fields

from dataflow_creator.model.issues import Issue, IssueCode, Severity
from dataflow_creator.model.layer import Layer, LayerModel, default_layer_models
from dataflow_creator.model.object_types import ObjectType, ObjectTypeCatalog, default_catalog


@dataclass
class FlowRow:
    """One input row = one connection source -> target, as entered in the table or imported.

    All values are kept as raw text so that invalid input can be shown and corrected.
    ``layer`` and ``level`` describe the target object within the selected layer model;
    they are coupled, either one is enough.
    The TLOGO fields may carry a subtype in the form "IOBJ/KYF".
    """

    source_name: str = ""
    source_description: str = ""
    source_tlogo: str = ""
    target_name: str = ""
    target_description: str = ""
    target_tlogo: str = ""
    layer: str = ""
    level: str = ""
    comment: str = ""

    def is_empty(self) -> bool:
        return not any(str(getattr(self, f.name)).strip() for f in fields(self))


REQUIRED_FIELDS = ("source_name", "source_tlogo", "target_name", "target_tlogo")


@dataclass(frozen=True)
class BwObject:
    """A node of the data flow. Objects with the same technical name are the same node.

    ``layer`` is the layer the object is loaded into (None for pure sources such as
    DataSources or source systems that are never a target).
    """

    key: str
    name: str
    description: str
    type: ObjectType
    layer: Layer | None


@dataclass(frozen=True)
class Connection:
    """An edge source -> target; ``source``/``target`` are object keys, ``row`` the input row."""

    source: str
    target: str
    layer: Layer
    comment: str
    row: int


@dataclass
class Dataflow:
    """The graph built from input rows, together with all validation findings."""

    layer_model: LayerModel
    objects: dict[str, BwObject] = field(default_factory=dict)
    connections: list[Connection] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return any(i.severity is Severity.ERROR for i in self.issues)

    def issues_for_row(self, row: int) -> list[Issue]:
        return [i for i in self.issues if i.row == row]

    def predecessors(self, key: str) -> list[str]:
        return [c.source for c in self.connections if c.target == key]

    def successors(self, key: str) -> list[str]:
        return [c.target for c in self.connections if c.source == key]

    @classmethod
    def build(
        cls,
        rows: list[FlowRow],
        layer_model: LayerModel | None = None,
        catalog: ObjectTypeCatalog | None = None,
    ) -> Dataflow:
        """Validate the rows and build the graph. Rows with errors are left out; empty rows are skipped.

        ``layer_model`` defaults to the default model of the bundled layer models.
        """
        layer_model = layer_model or default_layer_models().default
        return _Builder(layer_model, catalog or default_catalog()).build(rows)


def object_key(name: str) -> str:
    """Identity of an object: technical name, trimmed and case-insensitive."""
    return name.strip().casefold()


@dataclass
class _NodeDraft:
    name: str
    description: str
    type: ObjectType
    layer: Layer | None = None


class _Builder:
    def __init__(self, layer_model: LayerModel, catalog: ObjectTypeCatalog) -> None:
        self.layer_model = layer_model
        self.catalog = catalog
        self.flow = Dataflow(layer_model)
        self.nodes: dict[str, _NodeDraft] = {}
        self.edges: dict[tuple[str, str], Connection] = {}

    def build(self, rows: list[FlowRow]) -> Dataflow:
        for index, row in enumerate(rows):
            if not row.is_empty():
                self._add_row(index, row)
        self.flow.objects = {
            key: BwObject(key, d.name, d.description, d.type, d.layer) for key, d in self.nodes.items()
        }
        self.flow.connections = list(self.edges.values())
        return self.flow

    def _issue(self, severity: Severity, code: IssueCode, row: int, fld: str | None = None, **params) -> None:
        self.flow.issues.append(Issue(severity, code, row, fld, {k: str(v) for k, v in params.items()}))

    def _add_row(self, index: int, row: FlowRow) -> None:
        ok = True
        for name in REQUIRED_FIELDS:
            if not str(getattr(row, name)).strip():
                self._issue(Severity.ERROR, IssueCode.MISSING_FIELD, index, name)
                ok = False
        layer = self._parse_layer(index, row)
        ok = ok and layer is not None
        if not ok:
            return

        source_type = self._resolve(index, "source_tlogo", row.source_tlogo)
        target_type = self._resolve(index, "target_tlogo", row.target_tlogo)
        source = self._node(index, "source", row.source_name, row.source_description, source_type)
        target = self._node(index, "target", row.target_name, row.target_description, target_type)
        self._set_layer(index, target, layer)

        if source == target:
            self._issue(
                Severity.WARNING, IssueCode.SELF_LOOP, index, "target_name", name=row.target_name.strip()
            )
        if (source, target) in self.edges:
            first = self.edges[(source, target)]
            self._issue(
                Severity.WARNING,
                IssueCode.DUPLICATE_CONNECTION,
                index,
                source=self.nodes[source].name,
                target=self.nodes[target].name,
                first_row=first.row + 1,
            )
            return
        self.edges[(source, target)] = Connection(source, target, layer, row.comment.strip(), index)

    def _parse_layer(self, index: int, row: FlowRow) -> Layer | None:
        layer_text, level_text = str(row.layer).strip(), str(row.level).strip()
        if not layer_text and not level_text:
            self._issue(Severity.ERROR, IssueCode.MISSING_FIELD, index, "layer")
            return None
        by_layer = by_level = None
        if layer_text:
            try:
                by_layer = self.layer_model.parse(layer_text)
            except ValueError:
                self._issue(Severity.ERROR, IssueCode.INVALID_LAYER, index, "layer", value=layer_text)
                return None
        if level_text:
            try:
                by_level = self.layer_model.from_level(int(level_text))
            except ValueError:
                self._issue(
                    Severity.ERROR,
                    IssueCode.INVALID_LEVEL,
                    index,
                    "level",
                    value=level_text,
                    max=self.layer_model.max_level,
                )
                return None
        if by_layer and by_level and by_layer is not by_level:
            self._issue(
                Severity.ERROR,
                IssueCode.LAYER_LEVEL_MISMATCH,
                index,
                "level",
                layer=layer_text,
                level=level_text,
            )
            return None
        return by_layer or by_level

    def _resolve(self, index: int, fld: str, code: str) -> ObjectType:
        obj_type = self.catalog.resolve(code)
        if not obj_type.known:
            self._issue(Severity.WARNING, IssueCode.UNKNOWN_TLOGO, index, fld, tlogo=obj_type.tlogo)
        elif not obj_type.subtype_matched:
            self._issue(
                Severity.WARNING,
                IssueCode.UNKNOWN_SUBTYPE,
                index,
                fld,
                tlogo=obj_type.tlogo,
                subtype=obj_type.subtype or "",
            )
        return obj_type

    def _node(self, index: int, side: str, name: str, description: str, obj_type: ObjectType) -> str:
        name, description = name.strip(), description.strip()
        key = object_key(name)
        node = self.nodes.get(key)
        if node is None:
            self.nodes[key] = _NodeDraft(name, description, obj_type)
            return key
        if node.type.code != obj_type.code:
            self._issue(
                Severity.WARNING,
                IssueCode.CONFLICTING_TYPE,
                index,
                f"{side}_tlogo",
                name=node.name,
                first=node.type.code,
                other=obj_type.code,
            )
        if description:
            if not node.description:
                node.description = description
            elif node.description != description:
                self._issue(
                    Severity.WARNING,
                    IssueCode.CONFLICTING_DESCRIPTION,
                    index,
                    f"{side}_description",
                    name=node.name,
                    first=node.description,
                    other=description,
                )
        return key

    def _set_layer(self, index: int, key: str, layer: Layer) -> None:
        node = self.nodes[key]
        if node.layer is None:
            node.layer = layer
        elif node.layer is not layer:
            self._issue(
                Severity.WARNING,
                IssueCode.CONFLICTING_LEVEL,
                index,
                "layer",
                name=node.name,
                first=node.layer.level,
                other=layer.level,
            )
