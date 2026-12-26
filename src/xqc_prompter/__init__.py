"""xqc-prompter — Type like xQc. Ship like a Staff Engineer."""

from .compiler import (
    DOMAIN_PROFILES,
    VALID_DOMAINS,
    VALID_FORMATS,
    CompiledPrompt,
    clean_brain_dump,
    compile_prompt,
    detect_domain,
    detect_language,
    extract_constraints,
    render_output,
)

__version__ = "0.1.0"
__all__ = [
    "DOMAIN_PROFILES",
    "VALID_DOMAINS",
    "VALID_FORMATS",
    "CompiledPrompt",
    "__version__",
    "clean_brain_dump",
    "compile_prompt",
    "detect_domain",
    "detect_language",
    "extract_constraints",
    "render_output",
]
