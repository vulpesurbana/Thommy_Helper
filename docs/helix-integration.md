# Helix integration

Code errors in [Helix](https://helix-editor.com) don't come from LanguageTool
but from the same language servers Helix already uses. Thommy Helper reads
their diagnostics through a small proxy and places the raccoon (or another
animal) right on the faulty code.

It works with Helix's **default look** out of the box. Anything that differs
can be adjusted in the [configuration](configuration.md).

## How it works

```
 Helix ──stdin/stdout──► thommy-lsp-proxy ──► language server (e.g. rust-analyzer)
                               │
                               │ textDocument/publishDiagnostics
                               ▼
                     diagnostics store ($XDG_RUNTIME_DIR/thommy-helper/diagnostics)
                               │
 screenshot ─► OCR ─► Helix profile ─► diagnostics placed on screen ─► animals
```

1. **LSP proxy:** Helix starts `thommy-lsp-proxy` instead of the language server.
   The proxy starts the real server and passes every byte through unchanged.
   On the way back it copies all diagnostics into a small store.
   It also keeps a copy of every open document, so it can convert the
   server's columns into **visible terminal columns** (tabs expanded, wide
   characters such as CJK or emoji counted twice, any position encoding).
2. **Recognizing Helix:** the Helix profile looks for line numbers in the
   gutter and the status line with the mode (`NOR`, `INS`, `SEL`), the file
   name and the cursor position.
3. **Placing diagnostics:** the profile builds a model of the text area with one
   entry per screen row: which document line it shows and, for soft-wrapped
   lines, which part. Rows are evenly spaced, so misread numbers and empty
   lines don't matter. The terminal font has fixed width, so a visible column
   becomes an x position.
4. **No text check for code:** when Helix is recognized, LanguageTool is skipped;
   otherwise every variable name would be flagged as a typo.

## Setup

Install Thommy Helper so the commands are on your `PATH`:

```bash
pip install -e .   # provides thommy-lsp-proxy and thommy-check
```

Then put the proxy in front of your language servers in
`~/.config/helix/languages.toml`. Use the server's normal command as the
first argument:

```toml
[language-server.rust-analyzer]
command = "thommy-lsp-proxy"
args = ["rust-analyzer"]
```

If the server needs arguments, add them after the command:

```toml
[language-server.pyright]
command = "thommy-lsp-proxy"
args = ["pyright-langserver", "--stdio"]
```

`hx --health <language>` shows which language servers Helix uses for a language.

### Spelling and grammar in comments (recommended: Harper)

[`harper-ls`](https://github.com/Automattic/harper) checks English spelling
and grammar in comments and docstrings of many languages and has an official
Helix integration. Put it behind the proxy like any other language server:

```toml
[language-server.harper-ls]
command = "thommy-lsp-proxy"
args = ["harper-ls", "--stdio"]

[[language]]
name = "rust"
language-servers = ["rust-analyzer", "harper-ls"]
```

Thommy Helper knows Harper's diagnostics: spelling (rule `SpellCheck`) is
shown by the otter, everything else by the sea lion. `harper-ls` reports all
diagnostics as hints by default; Thommy Helper shows them anyway
(`max_severity_by_source` in the [configuration](configuration.md)).

Other spell checkers work the same way, e.g. `typos-lsp`:

```toml
[language-server.typos]
command = "thommy-lsp-proxy"
args = ["typos-lsp"]
```

Note that `language-servers` replaces Helix's default list for that language,
so list all servers you want. On NixOS, `harper-ls` comes with the `harper`
package.

## Supported Helix settings

| Helix setting | Default | Supported |
|---|---|---|
| `editor.line-number` | `absolute` | `absolute` and `relative`, detected automatically |
| `editor.soft-wrap` | off | on and off; wrapped rows are recognized |
| `editor.soft-wrap.wrap-indicator` | `↪ ` | other widths via `wrap_indicator_width` |
| `editor.gutters` | diagnostics, spacer, line-numbers, spacer, diff | other layouts via `gutter_after_numbers` |
| tabs | `tab-width` of the language (usually 4) | via `tab_width` |
| status line | mode, file name, …, cursor position | other mode names via `mode_names` |

Helix also shows diagnostics itself. Both can be used at the same time.

### Relative line numbers

With `line-number = "relative"`, Helix shows the distance to the cursor line
instead of the line number. The profile recognizes the "V" shape of these
numbers, finds the cursor row and takes the absolute cursor line from the
position in the status line (e.g. `13:5`).

### Soft wrap

Wrapped rows have no line number. The profile counts how many document lines
fit between two numbered rows; rows left over are continuations of the line
above. Their text starts after the wrap indicator.

### Single-digit line numbers

Tesseract tends to skip short, isolated text such as the line numbers 1–9.
The gutter is therefore read a second time, digits only, and the numbers
found there fill the gaps.

### Tabs and wide characters

Language servers count a tab as one character, the terminal shows it as up to
`tab_width` columns; CJK characters and most emoji take two columns. The proxy
converts every diagnostic using the document text, so the animal lands on the
right spot.

## Limitations

- Soft wrap: the column where a wrapped row starts is derived from the
  recognized text of the rows above. Very long words that Helix breaks in the
  middle can shift a diagnostic on a continuation row by one column.
- If the screenshot starts in the middle of a wrapped line (top of the window),
  its first rows are assumed to be unwrapped.
- Split views: the file name is taken from the lowest status line.
- Tested with rendered screenshots at terminal font sizes from 11 to 28 px,
  not yet with every terminal and theme.

## Adding other editors

Editor support is pluggable: a profile is a class with two methods,
`detect(lines, image, offset)` and `locate(view, diagnostic)`, registered in
`thommy/editors/__init__.py`. The LSP proxy itself works with any editor that
lets you configure the language server command.
