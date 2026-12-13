"""errata-guard core: data model, loader, schema validation and MCP server.

Everything imported here is the public core interface (schema v0.2). After the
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
    chip_match,
    load_dataset,
    match_specificity,
    normalize_id_value,
    part_matches,
    patterns_overlap,
)
from .models import (
    ChipInfo,
    Detectability,
    ErrataRecord,
    HandledBy,
    IdEncoding,
    IdSource,
    Impact,
    RevisionMap,
    SiliconRevision,
    SourceRef,
    Workaround,
    WorkaroundStatus,
)
from .resolve import (
    AmbiguousRevisionError,
    ChipNotCoveredError,
    RevisionReading,
    SharedRevisionValueError,
    UnconfirmedRevisionError,
    chips_in_text,
    read_revision,
    record_applies_to_part,
    resolve_chip,
    resolve_revision,
)
from .schema import SCHEMA_VERSION, SUPPORTED_SCHEMA_VERSIONS, validate_document
from .server import CORE_TOOL_NAMES, build_server
from .vocabulary import PeripheralVocabulary, canonical_peripheral, peripheral_vocabulary

__all__ = [
    "AmbiguousChipError",
    "AmbiguousRevisionError",
    "ChipNotCoveredError",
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
    "HandledBy",
    "IdEncoding",
    "IdSource",
    "Impact",
    "PeripheralVocabulary",
    "RevisionMap",
    "RevisionReading",
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "SharedRevisionValueError",
    "SiliconRevision",
    "SourceRef",
    "ToolConflictError",
    "UnconfirmedRevisionError",
    "UnknownChipError",
    "UnknownRevisionError",
    "ValidationProblem",
    "Workaround",
    "WorkaroundStatus",
    "build_server",
    "canonical_peripheral",
    "chip_match",
    "chips_in_text",
    "default_data_dir",
    "load_dataset",
    "match_specificity",
    "normalize_id_value",
    "part_matches",
    "patterns_overlap",
    "peripheral_vocabulary",
    "read_revision",
    "record_applies_to_part",
    "resolve_chip",
    "resolve_revision",
    "validate_document",
]
