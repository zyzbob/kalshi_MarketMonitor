#!/usr/bin/env bash
# Spawn the Mindbody app under Frida with SSL pinning disabled, so mitmproxy
# can read its API traffic. Run on the machine hosting the Android emulator.
#
# Prereqs (one-time): see ../README.md
#   - emulator running, rooted (an "AOSP"/no-Google-Play image)
#   - frida-server pushed to the device and running
#   - mitmproxy CA installed as a *system* cert
#   - mitmproxy running (see ../capture/run-mitm.sh)
set -euo pipefail

# Confirm the real package with:  frida-ps -Uai | grep -i mindbody
PACKAGE="${1:-com.mindbodyonline.connect}"

echo "[*] Spawning $PACKAGE under Frida (Ctrl-C to stop)…"
frida -U -l "$(dirname "$0")/ssl-unpinning.js" -f "$PACKAGE" --no-pause
