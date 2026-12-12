"""errata-guard core: data model, loader, schema validation and MCP server.

Everything imported here is the public core interface (schema v0.1). After the
interface is frozen it changes only through a reviewed and approved PR.
"""

from .errors import (
    AmbiguousChipError,
    DataValidationError,
    ErrataGuardError,
    ToolConflictError,
    UnknownChipError,
    UnknownRevisionError,
    ValidationProblem,
)
from .extensions import EXTENSION_GROUP, ExtensionContext, ExtensionResult
from .loader import (
    DATA_DIR_ENV,
    ErrataDataset,
    default_data_dir,
    load_dataset,
    normalize_id_value,
    part_matches,
    patterns_overlap,
)
from .models import (
    ChipInfo,
    Detectability,
    ErrataRecord,
    IdSource,
    RevisionMap,
    SiliconRevision,
    SourceRef,
    Workaround,
    WorkaroundStatus,
)
from .schema import SCHEMA_VERSION, validate_document
from .server import CORE_TOOL_NAMES, build_server

__all__ = [
    "AmbiguousChipError",
    "CORE_TOOL_NAMES",
    "ChipInfo",
    "DATA_DIR_ENV",
    "DataValidationError",
    "Detectability",
    "EXTENSION_GROUP",
    "ErrataDataset",
    "ErrataGuardError",
    "ErrataRecord",
    "ExtensionContext",
    "ExtensionResult",
    "IdSource",
    "RevisionMap",
    "SCHEMA_VERSION",
    "SiliconRevision",
    "SourceRef",
    "ToolConflictError",
    "UnknownChipError",
    "UnknownRevisionError",
    "ValidationProblem",
    "Workaround",
    "WorkaroundStatus",
    "build_server",
    "default_data_dir",
    "load_dataset",
    "normalize_id_value",
    "part_matches",
    "patterns_overlap",
    "validate_document",
]
