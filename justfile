set positional-arguments

pixi := env("PIXI_BIN", shell("if test -x ./.tools/pixi; then printf %s ./.tools/pixi; else printf %s pixi; fi"))

default:
    @just --list

pixi-version:
    @printf 'Pixi: %s\n' {{quote(pixi)}}
    @{{quote(pixi)}} --version

bootstrap:
    bash scripts/bootstrap.sh

install: bootstrap
    {{quote(pixi)}} install --locked

doctor:
    {{quote(pixi)}} run --locked --no-install doctor

smoke:
    env -u DISPLAY -u WAYLAND_DISPLAY -u XAUTHORITY timeout --kill-after=15s 600s {{quote(pixi)}} run --locked --no-install smoke

image output:
    @test -d "$(dirname -- "$1")" || { echo "Create the PNG output directory first." >&2; exit 1; }
    env -u DISPLAY -u WAYLAND_DISPLAY -u XAUTHORITY PYTHONUNBUFFERED=1 timeout --kill-after=15s 600s {{quote(pixi)}} run --locked --no-install python scripts/smoke_render.py "$1"

verify-image image:
    {{quote(pixi)}} run --locked --no-install python scripts/smoke_render.py --verify-only "$1"

gui *args:
    @test -n "${DISPLAY:-}" && xdpyinfo >/dev/null || { echo "Use an authorized Kasm X11 session (DISPLAY and XAUTHORITY)." >&2; exit 1; }
    {{quote(pixi)}} run --locked --no-install isaacsim "$@"

gui-isolated *args:
    mkdir -p .run-results/kasm
    just gui --/app/settings/loadUserConfig=false --/app/settings/persistent=false --/app/userConfigPath="$PWD/.run-results/kasm/user.config.json" "$@"

gui-windows:
    wmctrl -lG

gui-capture window output:
    #!/usr/bin/env bash
    set -euo pipefail
    xwd -silent -id "$1" | ffmpeg -nostdin -loglevel error -n -f image2pipe -vcodec xwd -i - -frames:v 1 -c:v png -f image2 "$2"

# Run in a private host or container. Kit listens on all interfaces.
webrtc-sim *args:
    env -u DISPLAY -u WAYLAND_DISPLAY -u XAUTHORITY {{quote(pixi)}} run --locked --no-install isaacsim isaacsim.exp.full.streaming.kit --no-window --/exts/omni.kit.livestream.app/primaryStream/publicIp=127.0.0.1 --/exts/omni.kit.livestream.app/primaryStream/signalPort=49100 --/exts/omni.kit.livestream.app/primaryStream/streamPort=47998 --/isaac/startup/ros_bridge_extension= "$@"

webrtc-viewer:
    bash scripts/webrtc_viewer.sh

camera-demo *args:
    env -u DISPLAY -u WAYLAND_DISPLAY -u XAUTHORITY PYTHONUNBUFFERED=1 {{quote(pixi)}} run --locked --no-install python scripts/camera_demo.py "$@"

browser-install:
    npm install --cache .run-results/npm-cache --prefix .run-results/browser --ignore-scripts playwright@1.56.1
    @if test -z "${CHROME_BIN:-}"; then .run-results/browser/node_modules/.bin/playwright install chromium; fi

browser-check mode output:
    node scripts/browser_check.cjs "$@"

webrtc-encoder:
    ffmpeg -hide_banner -loglevel error -f lavfi -i color=c=red:s=1920x1080:r=30 -frames:v 1 -pix_fmt yuv420p -c:v h264_nvenc -f null -
