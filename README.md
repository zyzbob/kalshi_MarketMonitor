# Mindbody headless booking

Booking on the Mindbody **website** is slow because of the Cloudflare challenge
and login quirks. The Mindbody **Android app** is faster because it doesn't use
the website at all — it talks to a JSON backend with no interactive Cloudflare
challenge, and its checkout is a shorter sequence of calls.

This project's goal: **replay the app's API calls from a fast headless Python
script** — no browser, no Cloudflare JS. Your studio doesn't expose the official
Mindbody API, so we discover the app's *internal* calls by capturing them once.

```
capture the app's traffic once  ──►  map the calls  ──►  replay them headless
   (emulator + mitmproxy + Frida)     (inspect_capture)     (mindbody/client.py)
```

If a call proves too locked down to replay, the same emulator can instead drive
the app's UI with Appium — but replay is the fast path, so try it first.

> Scope: this automates **your own** account booking **your own** classes. The
> capture step inspects traffic from an app on a device you control. Keep
> `captures/`, `.env`, `tokens.json`, and `config/studio.yaml` out of git — they
> hold credentials and tokens. They're already in `.gitignore`.

---

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # fill in email/password/site id
cp config/studio.example.yaml config/studio.yaml
```

The capture steps below run on a machine that can run an Android emulator with
hardware acceleration (your laptop/desktop) — not a headless cloud container.

---

## Phase 1 — Capture the app's traffic (one time)

### 1. An inspectable emulator
Use Android Studio's emulator with an image **without** Google Play (an
"AOSP"/"Google APIs" image), because those let you get root, which you need to
install a system CA. Create the AVD, then:

```bash
emulator -avd <name> -writable-system
adb root && adb remount
```

### 2. Trust mitmproxy's CA as a *system* cert
Modern Android ignores user-installed CAs for app traffic, so install it at the
system level:

```bash
# generates ~/.mitmproxy/mitmproxy-ca-cert.cer on first run
mitmdump &>/dev/null & sleep 2; kill %1
HASH=$(openssl x509 -inform PEM -subject_hash_old -in ~/.mitmproxy/mitmproxy-ca-cert.cer | head -1)
cp ~/.mitmproxy/mitmproxy-ca-cert.cer "/tmp/$HASH.0"
adb push "/tmp/$HASH.0" /system/etc/security/cacerts/
adb shell chmod 644 "/system/etc/security/cacerts/$HASH.0"
adb reboot
```

### 3. frida-server on the device
Download the `frida-server` matching the emulator ABI (usually `x86_64`) from
the Frida releases, then:

```bash
adb push frida-server-*-android-x86_64 /data/local/tmp/frida-server
adb shell "chmod 755 /data/local/tmp/frida-server && /data/local/tmp/frida-server &"
frida-ps -U | head            # confirms the host can reach frida-server
```

### 4. Point the emulator at mitmproxy
Settings → Wi-Fi → modify network → Proxy = Manual, host = your machine's LAN IP,
port = 8080. Then start the capture proxy:

```bash
./capture/run-mitm.sh          # mitmdump + the Mindbody-isolating addon
```

### 5. Launch the app with pinning disabled, then book once
Find the real package name and spawn it under Frida:

```bash
frida-ps -Uai | grep -i mindbody     # likely com.mindbodyonline.connect
./frida/run-capture.sh com.mindbodyonline.connect
```

Now **in the app: log in and book a class for real.** Every Mindbody API call is
written to `captures/flows.jsonl`.

---

## Phase 2 — Map the calls

```bash
python scripts/inspect_capture.py        # ordered list of API calls
python scripts/inspect_capture.py --full 7   # dump bodies for one call
```

Find and copy into `config/studio.yaml` + `mindbody/client.py`:
- the **token** call (login) → `auth.token_url`, `client_id`, `scope`, grant shape
- the API **base host** → `api.base_url` (the JSON host, *not* `mindbody.io`)
- the **list classes** and **add-to-cart / checkout** calls → `booking.*`
- the app's **User-Agent** and any required app-version headers

Fill in the `TODO` / `NotImplementedError` spots in `mindbody/client.py`.

---

## Phase 3 — Book headless (fast)

```bash
python scripts/book.py --date 2026-06-14                 # list classes
python scripts/book.py --date 2026-06-14 --class-id 12345  # book
```

This runs with no browser and no Cloudflare challenge — the slow part is gone.

---

## Layout

| Path | Purpose |
|---|---|
| `frida/ssl-unpinning.js` | disables SSL pinning so traffic is readable |
| `frida/run-capture.sh` | spawns the app under Frida |
| `capture/mitm_addon.py` | logs only Mindbody API calls → `captures/flows.jsonl` |
| `capture/run-mitm.sh` | starts mitmproxy with the addon |
| `scripts/inspect_capture.py` | summarize / dump captured calls |
| `mindbody/client.py` | headless replay client (fill TODOs from capture) |
| `scripts/book.py` | CLI entrypoint |

## Fallback: drive the app UI with Appium
If the booking call can't be replayed (e.g. signed request bodies), automate the
app's UI on the same emulator with Appium + UiAutomator2. Slower than replay, but
it leans on the app's "fewer clicks" flow and avoids the web entirely.
```
