"""Validation findings for data flow input.

Issues carry a code and parameters instead of text; the UI turns them into a message
via the i18n key ``issue.<code>``. The placeholder ``{field}`` is filled by the UI with the
translated name of ``Issue.field`` (key ``field.<name>``).
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from enum import Enum


class Severity(Enum):
    WARNING = "warning"  # row is used, but something looks wrong (e.g. default icon)
    ERROR = "error"  # row cannot be used and is left out of the diagram


class IssueCode(Enum):
    MISSING_FIELD = "missing_field"
    INVALID_LAYER = "invalid_layer"
    INVALID_LEVEL = "invalid_level"
    LAYER_LEVEL_MISMATCH = "layer_level_mismatch"
    UNKNOWN_TLOGO = "unknown_tlogo"
    UNKNOWN_SUBTYPE = "unknown_subtype"
    SELF_LOOP = "self_loop"
    DUPLICATE_CONNECTION = "duplicate_connection"
    CONFLICTING_TYPE = "conflicting_type"
    CONFLICTING_DESCRIPTION = "conflicting_description"
    CONFLICTING_LEVEL = "conflicting_level"

    @property
    def i18n_key(self) -> str:
        return f"issue.{self.value}"


@dataclass(frozen=True)
class Issue:
    """A validation finding.

    ``row`` is the 0-based index of the input row, ``field`` the name of the affected
    ``FlowRow`` attribute (if any), ``params`` the placeholders for the i18n message.
    """

    severity: Severity
    code: IssueCode
    row: int
    field: str | None = None
    params: dict[str, str] = dataclasses.field(default_factory=dict)
