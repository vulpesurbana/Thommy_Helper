# Configuration

Thommy Helper works without any configuration. To change something, create
`~/.config/thommy-helper/config.toml` and set only the keys you want to
change; everything else keeps its default.

## Defaults

```toml
[languagetool]
url = "http://localhost:8081"

# error kind → animal
[animals]
spelling = "otter"
grammar = "sea_lion"
style = "sea_lion"
code = "raccoon"

# diagnostic source (as reported by the language server) → error kind
# every source not listed here counts as "code"
[sources]
typos = "spelling"
typos-lsp = "spelling"
harper = "grammar"
harper-ls = "grammar"

[diagnostics]
# 1 = errors only, 2 = + warnings, 3 = + info, 4 = + hints
max_severity = 2

[editors.helix]
enabled = true
mode_names = ["NOR", "INS", "SEL"]   # first item(s) of the status line
line_numbers = "absolute"            # "relative" is not supported yet
gutter_after_numbers = 2             # columns between line number and text
skip_text_check = true               # don't run LanguageTool on Helix windows
```

## Examples

Show warnings and hints from language servers too:

```toml
[diagnostics]
max_severity = 4
```

Your own Helix gutter without the diff column (`gutters = ["diagnostics", "line-numbers", "spacer"]`):

```toml
[editors.helix]
gutter_after_numbers = 1
```

A linter whose messages should be shown by the sea lion:

```toml
[sources]
vale = "style"
```

## Environment variables

| Variable | Meaning |
|---|---|
| `THOMMY_DIAGNOSTICS_DIR` | Where the LSP proxy stores diagnostics (default `$XDG_RUNTIME_DIR/thommy-helper/diagnostics`) |
| `XDG_CONFIG_HOME` | Base directory of the config file (default `~/.config`) |
