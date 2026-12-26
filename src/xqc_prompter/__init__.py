"""xqc-prompter — Type like xQc. Ship like a Staff Engineer. (V3 Self-Refining Second Brain)"""

from .brain import (
    default_brain_path,
    import_dislikes_markdown,
    load_brain,
    matching_memory,
    record_history,
    remember_taste,
    remove_alias,
    resolve_aliases,
    save_brain,
    set_alias,
)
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
from .context import format_workspace_lines, sniff_workspace
from .refiner import audit_spec, learn_feedback, refine_prompt
from .runner import SUPPORTED_AGENTS, build_agent_command, detect_available_agent, run_with_agent

__version__ = "0.3.0"
__all__ = [
    "DOMAIN_PROFILES",
    "SUPPORTED_AGENTS",
    "VALID_DOMAINS",
    "VALID_FORMATS",
    "CompiledPrompt",
    "__version__",
    "audit_spec",
    "build_agent_command",
    "clean_brain_dump",
    "compile_prompt",
    "default_brain_path",
    "detect_available_agent",
    "detect_domain",
    "detect_language",
    "extract_constraints",
    "format_workspace_lines",
    "import_dislikes_markdown",
    "learn_feedback",
    "load_brain",
    "matching_memory",
    "record_history",
    "refine_prompt",
    "remember_taste",
    "remove_alias",
    "render_output",
    "resolve_aliases",
    "run_with_agent",
    "save_brain",
    "set_alias",
    "sniff_workspace",
]
