#!/usr/bin/env bash
# Build and serve NVIDIA's local WebRTC sample in an ignored directory.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/.run-results/webrtc"
mkdir -p "$work"
cd "$work"
export npm_config_userconfig="$work/npmrc"
export npm_config_cache="$work/npm-cache"
printf '%s\n' '@nvidia:registry=https://edge.urm.nvidia.com/artifactory/api/npm/omniverse-client-npm/' >"$npm_config_userconfig"

if [[ ! -f viewer/web-viewer/src/main.tsx || ! -d viewer/web-viewer/dist ]]; then
    if [[ ! -f viewer/web-viewer/src/main.tsx ]]; then
        npx --yes @nvidia/create-ov-web-rtc-app@2.1.5 --name=web-viewer \
            --sample=local-sample --external --outputDir="$work/viewer" sample-app --framework=react
    fi
    cd viewer/web-viewer
    python3 - <<'PY'
from pathlib import Path

source = Path("src/main.tsx")
text = source.read_text()
server = "            signalingServer: '127.0.0.1',"
options = server + """
            signalingPort: 49100,
            mediaServer: '127.0.0.1',
            mediaPort: 47998,
            forceWSS: false,"""
if options not in text:
    if text.count(server) != 1:
        raise SystemExit("NVIDIA Web Viewer template did not match the expected configuration")
    source.write_text(text.replace(server, options))
PY
    npm pkg set 'dependencies.@nvidia/ov-web-rtc=6.8.2'
    if [[ -f package-lock.json ]]; then
        npm ci --ignore-scripts
    else
        npm install --ignore-scripts
    fi
    npm run build
    cd "$work"
fi

cd viewer/web-viewer
exec ./node_modules/.bin/vite preview --host 127.0.0.1 --port 8210 --strictPort
