"""Configuration.

Defaults match a standard setup. Anything can be overridden in
``~/.config/thommy-helper/config.toml``; only the keys you set change.

Example:

    [editors.helix]
    gutter_after_numbers = 2

    [sources]
    typos = "spelling"
"""

from __future__ import annotations

import copy
import os
import tomllib
from pathlib import Path

DEFAULTS: dict = {
    # which checker handles text in which language:
    # "harper" (English only, fast, no server) or "languagetool" (needs a server)
    # if harper-cli is not installed, LanguageTool is used instead
    "text": {"english": "harper", "german": "languagetool"},
    "languagetool": {"url": "http://localhost:8081"},
    "harper": {"command": "harper-cli", "dialect": "us"},
    # error kind → animal
    "animals": {
        "spelling": "otter",
        "grammar": "sea_lion",
        "style": "sea_lion",
        "code": "raccoon",
    },
    # diagnostic source (lower case) → error kind; everything else is "code".
    # "source:code" entries match a single rule, e.g. Harper's spell check
    "sources": {
        "harper:spellcheck": "spelling",
        "typos": "spelling",
        "typos-lsp": "spelling",
        "harper": "grammar",
        "harper-ls": "grammar",
    },
    "diagnostics": {
        # 1 = errors only, 2 = + warnings, 3 = + info, 4 = + hints
        "max_severity": 2,
        # per source; harper-ls reports everything as a hint by default
        "max_severity_by_source": {"harper": 4},
    },
    "editors": {
        "helix": {
            "enabled": True,
            # mode names shown at the start of Helix's status line
            "mode_names": ["NOR", "INS", "SEL"],
            # "auto" detects absolute or relative line numbers
            # ("absolute" is Helix's default; "relative" = editor.line-number = "relative")
            "line_numbers": "auto",
            # columns between the line number and the text
            # (default gutters: line-numbers, spacer, diff → 2)
            "gutter_after_numbers": 2,
            # skip LanguageTool for windows showing Helix (code would be flagged)
            "skip_text_check": True,
            # columns a tab takes on screen (Helix default for most languages: 4)
            "tab_width": 4,
            # columns of the soft-wrap indicator at the start of wrapped rows
            # (Helix default editor.soft-wrap.wrap-indicator = "↪ " → 2)
            "wrap_indicator_width": 2,
        },
    },
}


def config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "thommy-helper" / "config.toml"


def _merge(base: dict, override: dict) -> dict:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load(path: Path | None = None) -> dict:
    config = copy.deepcopy(DEFAULTS)
    path = path or config_path()
    if path.exists():
        with path.open("rb") as f:
            _merge(config, tomllib.load(f))
    return config
