"""check-garment: Zero-dependency local 3D garment pattern checker CLI & HTML baker."""

from .catalog import (
    ALL_ALIASES,
    STRETCH_PROFILES,
    STRUCTURES,
    evaluate_candidate,
    resolve_slug,
    run_sweep,
)

__version__ = "0.6.0"
__all__ = [
    "ALL_ALIASES",
    "STRETCH_PROFILES",
    "STRUCTURES",
    "__version__",
    "evaluate_candidate",
    "resolve_slug",
    "run_sweep",
]
