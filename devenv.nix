{ pkgs, ... }:
{
  languages.elm.enable = true;

  packages = [
    pkgs.elmPackages.elm
    pkgs.elmPackages.elm-format
    pkgs.elmPackages.elm-test
    pkgs.elmPackages.elm-review
    pkgs.nodejs
  ];

  # npm dependencies (vite, vite-plugin-elm) are installed on first use.
  scripts.install.exec = ''
    set -euo pipefail
    cd "$DEVENV_ROOT"
    npm ci --no-audit --no-fund
  '';

  scripts.build.exec = ''
    set -euo pipefail
    cd "$DEVENV_ROOT"
    [ -d node_modules ] || npm ci --no-audit --no-fund
    npx vite build
  '';

  scripts.dev.exec = ''
    set -euo pipefail
    cd "$DEVENV_ROOT"
    [ -d node_modules ] || npm ci --no-audit --no-fund
    exec npx vite
  '';

  scripts.preview.exec = ''
    set -euo pipefail
    cd "$DEVENV_ROOT"
    [ -d dist ] || npx vite build
    exec npx vite preview
  '';

  # `watch`: Vite dev server plus elm-test re-running on every change.
  scripts.watch.exec = ''
    set -euo pipefail
    cd "$DEVENV_ROOT"
    [ -d node_modules ] || npm ci --no-audit --no-fund
    npx vite &
    vite_pid=$!
    trap 'kill "$vite_pid" 2>/dev/null || true' EXIT
    elm-test --watch "$@"
  '';

  scripts.test.exec = ''
    set -e
    cd "$DEVENV_ROOT"
    # shipped and precached files the Elm code names (elm-test cannot read files)
    node tests/static-files.mjs
    elm-test "$@"
  '';

  scripts.format.exec = ''
    cd "$DEVENV_ROOT"
    elm-format --yes src tests
  '';

  enterShell = ''
    echo "Aarrekartta: komennot install, dev, build, preview, watch, test, format"
  '';
}
