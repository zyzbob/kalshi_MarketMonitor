#!/usr/bin/env bash
# Start mitmproxy with the Mindbody-isolating addon.
# Point the emulator's Wi-Fi proxy at <host-ip>:8080 first.
set -euo pipefail
cd "$(dirname "$0")/.."
mitmdump -s capture/mitm_addon.py --listen-port "${PORT:-8080}"
