{
  description = "Thommy Helper: comic animals point out mistakes in code and text on your screen";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});

      # Tesseract with only the languages Thommy Helper needs (default would pull in all)
      tesseractFor = pkgs: pkgs.tesseract.override { enableLanguages = [ "deu" "eng" ]; };

      pythonDepsFor = pkgs: ps: [
        ps.pillow
        (ps.pytesseract.override { tesseract = tesseractFor pkgs; })
      ];

      fontDirFor = pkgs: "${pkgs.dejavu_fonts}/share/fonts/truetype";
    in
    {
      packages = forAllSystems (pkgs: rec {
        thommy-helper = pkgs.python3Packages.buildPythonApplication {
          pname = "thommy-helper";
          version = "0.1.0";
          pyproject = true;
          src = ./.;

          build-system = [ pkgs.python3Packages.setuptools ];
          dependencies = pythonDepsFor pkgs pkgs.python3Packages;

          # harper-cli for English text, found on PATH at runtime
          makeWrapperArgs = [ "--prefix" "PATH" ":" (pkgs.lib.makeBinPath [ pkgs.harper ]) ];

          nativeCheckInputs = [ pkgs.python3Packages.pytestCheckHook ];
          preCheck = ''
            export THOMMY_FONT_DIR=${fontDirFor pkgs}
          '';

          meta = {
            description = "Comic animals point out mistakes in code and text on your screen";
            homepage = "https://github.com/vulpesurbana/Thommy_Helper";
            platforms = pkgs.lib.platforms.linux;
            mainProgram = "thommy-check";
          };
        };
        default = thommy-helper;
      });

      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [
            (pkgs.python3.withPackages (ps: pythonDepsFor pkgs ps ++ [ ps.pytest ]))
            (tesseractFor pkgs)
            pkgs.languagetool # provides languagetool-http-server
            pkgs.harper # provides harper-cli and harper-ls
          ];
          THOMMY_FONT_DIR = fontDirFor pkgs;
          shellHook = ''
            export PYTHONPATH="$PWD''${PYTHONPATH:+:$PYTHONPATH}"
            echo "Thommy Helper dev shell: python -m pytest, harper-cli, languagetool-http-server --port 8081"
          '';
        };
      });
    };
}
