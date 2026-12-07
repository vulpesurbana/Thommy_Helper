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
2. **Recognizing Helix:** the Helix profile looks for absolute line numbers in
   the gutter and the status line with the mode (`NOR`, `INS`, `SEL`) and the
   file name.
3. **Placing diagnostics:** the line numbers give the row of each line (fitted
   to a straight line, so misread numbers and empty lines don't matter). The
   terminal font has fixed width, so the column becomes an x position.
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

### Spelling in comments (optional)

Language servers such as `typos-lsp` (spelling) or `harper-ls` (spelling and
grammar) also work through the proxy. Their diagnostics are shown by the
otter or sea lion instead of the raccoon (see `sources` in the
[configuration](configuration.md)).

```toml
[language-server.typos]
command = "thommy-lsp-proxy"
args = ["typos-lsp"]

[[language]]
name = "rust"
language-servers = ["rust-analyzer", "typos"]
```

Note that `language-servers` replaces Helix's default list for that language,
so list all servers you want.

## Requirements and defaults

| Helix setting | Default | Supported |
|---|---|---|
| `editor.line-number` | `absolute` | `absolute` only (relative: planned) |
| `editor.gutters` | diagnostics, spacer, line-numbers, spacer, diff | other layouts via `gutter_after_numbers` |
| status line | mode, then file name | other mode names via `mode_names` |

Helix also shows diagnostics itself. Both can be used at the same time.

## Limitations

- Relative line numbers are not supported yet.
- Soft wrap (`editor.soft-wrap`) shifts wrapped lines; diagnostics after a
  wrapped line may be placed one row off.
- Tabs and wide characters (e.g. emoji, CJK) in front of an error shift the column.
- Split views: the file name is taken from the status line of the lowest split.

## Adding other editors

Editor support is pluggable: a profile is a class with two methods,
`detect(lines, image, offset)` and `locate(view, diagnostic)`, registered in
`thommy/editors/__init__.py`. The LSP proxy itself works with any editor that
lets you configure the language server command.
