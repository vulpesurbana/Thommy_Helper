# Installation

Thommy Helper targets **NixOS**. The repository is a Nix flake: it provides the
package (with Tesseract and its German and English language data) and a
development shell.

## 1. Try it without installing

```bash
nix run github:vulpesurbana/Thommy_Helper -- screenshot.png --ocr-only
```

## 2. Install on NixOS

Add the flake to your system flake and install the package:

```nix
# flake.nix of your system
{
  inputs.thommy-helper.url = "github:vulpesurbana/Thommy_Helper";

  outputs = { nixpkgs, thommy-helper, ... }: {
    nixosConfigurations.my-machine = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        ./configuration.nix
        ({ pkgs, ... }: {
          environment.systemPackages = [
            thommy-helper.packages.${pkgs.system}.default
          ];
        })
      ];
    };
  };
}
```

This installs the commands `thommy-check` (checker service) and
`thommy-lsp-proxy` (for the [Helix integration](helix-integration.md)).
Tesseract with German and English and [Harper](https://github.com/Automattic/harper)
for English text are included.

## 3. LanguageTool (German spelling and grammar)

English text is checked by Harper, which needs no server. For German,
LanguageTool is used. NixOS has a module for the LanguageTool server. It runs locally, so your text
never leaves your machine:

```nix
# configuration.nix
services.languagetool.enable = true;   # listens on localhost:8081
```

Thommy Helper expects the server at `http://localhost:8081`, which is the
module's default. A different address can be set in the
[configuration](configuration.md) or with `--languagetool`.

## 4. Try it

```bash
thommy-check screenshot.png --ocr-only
thommy-check screenshot.png
```

## 5. Helix (optional)

See [Helix integration](helix-integration.md). With Home Manager, the
`languages.toml` settings go into `programs.helix.languages`.

## Development shell

```bash
git clone https://github.com/vulpesurbana/Thommy_Helper
cd Thommy_Helper
nix develop          # Python, Tesseract (deu+eng), Harper, LanguageTool, DejaVu fonts
python -m pytest
```

## Other distributions

Thommy Helper is plain Python and also runs elsewhere. You need Tesseract
with German data, Python ≥ 3.11, optionally `harper-cli` for English
(`cargo install harper-cli`) and Java for LanguageTool, e.g. on Debian/Ubuntu:

```bash
sudo apt install tesseract-ocr tesseract-ocr-deu default-jre
pip install -e .
```

## A note on Wayland

GNOME is Wayland-only since version 50. There, regular applications may
neither draw freely positioned overlays nor take screenshots without asking.
That's why the overlay will be a GNOME Shell extension (not built yet, see
[Architecture](architecture.md#decisions)).
