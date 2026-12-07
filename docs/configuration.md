# Configuration

Thommy Helper works without any configuration. To change something, create
`~/.config/thommy-helper/config.toml` and set only the keys you want to
change; everything else keeps its default.

## Defaults

```toml
# which checker handles text in which language: "harper" (English only,
# fast, no server) or "languagetool" (needs a server); if harper-cli is
# missing, LanguageTool is used instead
[text]
english = "harper"
german = "languagetool"

[languagetool]
url = "http://localhost:8081"

[harper]
command = "harper-cli"
dialect = "us"                       # us, uk, au, ca, …

# error kind → animal
[animals]
spelling = "otter"
grammar = "sea_lion"
style = "sea_lion"
code = "raccoon"

# diagnostic source (as reported by the language server) → error kind
# every source not listed here counts as "code"; "source:code" matches one rule
[sources]
"harper:spellcheck" = "spelling"
typos = "spelling"
typos-lsp = "spelling"
harper = "grammar"
harper-ls = "grammar"

[diagnostics]
# 1 = errors only, 2 = + warnings, 3 = + info, 4 = + hints
max_severity = 2
# per source; harper-ls reports everything as a hint by default
max_severity_by_source = { harper = 4 }

[editors.helix]
enabled = true
mode_names = ["NOR", "INS", "SEL"]   # first item(s) of the status line
line_numbers = "auto"                # "auto", "absolute" or "relative"
gutter_after_numbers = 2             # columns between line number and text
skip_text_check = true               # don't run LanguageTool on Helix windows
tab_width = 4                        # columns a tab takes on screen
wrap_indicator_width = 2             # columns of the soft-wrap indicator ("↪ ")
```

## Examples

Use LanguageTool for English too (e.g. without Harper installed on purpose):

```toml
[text]
english = "languagetool"
```

British English for Harper:

```toml
[harper]
dialect = "uk"
```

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

Tabs 8 columns wide:

```toml
[editors.helix]
tab_width = 8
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
