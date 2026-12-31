"""check-garment: Zero-dependency local 3D garment pattern checker CLI & HTML baker."""

def __getattr__(name):
    # Keep the agent path independent of optional preset data.
    if name in __all__:
        from . import catalog
        return getattr(catalog, name)
    raise AttributeError(name)


__version__ = "0.10.1"
__all__ = [
    "ALL_ALIASES",
    "STRETCH_PROFILES",
    "STRUCTURES",
    "__version__",
    "evaluate_candidate",
    "resolve_slug",
    "run_sweep",
]
