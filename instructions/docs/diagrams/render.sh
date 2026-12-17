#!/usr/bin/env bash
set -euo pipefail

if (( $# > 1 )); then
    printf 'Usage: %s [preview-directory]\n' "$0" >&2
    exit 2
fi
if ! command -v node >/dev/null || ! command -v npm >/dev/null; then
    printf 'Install Node.js 22.13.0 or newer with npm to render the diagrams.\n' >&2
    exit 1
fi
node -e '
    const [major, minor] = process.versions.node.split(".").map(Number);
    if (major < 22 || (major === 22 && minor < 13)) {
        console.error("Mermaid CLI 12.2.0 requires Node.js 22.13.0 or newer.");
        process.exit(1);
    }
'

browser_path=${BROWSER_PATH:-}
if [[ -z "$browser_path" ]]; then
    for browser in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge microsoft-edge-stable; do
        if browser_path=$(command -v "$browser"); then
            break
        fi
    done
fi
if [[ ! -f "$browser_path" || ! -x "$browser_path" ]]; then
    printf 'Install Chrome, Chromium, or Edge, or set BROWSER_PATH to its executable.\n' >&2
    exit 1
fi

diagram_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
preview_directory=${1:-}
if [[ -n "$preview_directory" ]]; then
    mkdir -p -- "$preview_directory"
fi

browser_config=$(mktemp)
trap 'unlink -- "$browser_config"' EXIT
node -p 'JSON.stringify({executablePath: require("node:path").resolve(process.argv[1]), headless: true})' \
    "$browser_path" > "$browser_config"

export PUPPETEER_SKIP_DOWNLOAD=true
mmdc=(npm exec --yes --package @mermaid-js/mermaid-cli@12.2.0 -- mmdc -p "$browser_config" -b white)
for source in "$diagram_root"/*.mmd; do
    name=$(basename -- "$source" .mmd)
    printf 'Rendering %s.mmd\n' "$name"
    "${mmdc[@]}" -i "$source" -o "$diagram_root/$name.svg" --no-font-embed
    if [[ -n "$preview_directory" ]]; then
        "${mmdc[@]}" -i "$source" -o "$preview_directory/$name.png"
    fi
done
