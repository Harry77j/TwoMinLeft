<div align="center">

# ⏱️ Conference Timer

**Offline-first stage & session timer for academic conferences, seminars, and moderated talks.**  
Zero dependencies · Drift-free monotonic clock · Dual-monitor Stage Display · Event-driven SSE Web Mirror

[![Version](https://img.shields.io/badge/version-v0.2-38bdf8?style=flat-square)](https://github.com/Harry77j/conference-timer/releases)
[![Python](https://img.shields.io/badge/python-3.10%2B-10b981?style=flat-square)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/dependencies-zero%20(stdlib)-22c55e?style=flat-square)](#run-from-source)
[![Platform](https://img.shields.io/badge/platform-Windows%20(.exe)%20%7C%20Cross--platform%20Python-6366f1?style=flat-square)](#quick-start)
[![License: MIT](https://img.shields.io/badge/license-MIT-f59e0b?style=flat-square)](LICENSE)

[Why?](#why-this-exists) • [Features](#features) • [Architecture](#how-it-works) • [Quick Start](#quick-start) • [Shortcuts](#keyboard-shortcuts) • [Web Mirror & Tunnels](#web-mirror--public-sharing) • [FAQ](#faq)

</div>

---

## Why This Exists

Most conference timers fall into two extremes: **simple web timers** that stop working on flaky venue Wi-Fi, or **paid SaaS stage timers** that require accounts, subscriptions, and constant internet access.

**Conference Timer** runs as a single zero-dependency desktop app that works **100% offline**, keeps projector digits massive and legible from across the room, and lets you mirror the live countdown to **any speaker's laptop or phone** over LAN or a one-click HTTPS tunnel—with **no speaker login required**.

| Capability | Typical Web Timer | Paid SaaS Stage Timer | Conference Timer (`v0.2`) |
|---|:---:|:---:|:---:|
| Works offline (no Wi-Fi required) | ⚠️ Limited | ❌ | ✅ |
| No account / no subscription | ✅ | ❌ | ✅ |
| Separate **Talk**, **Q&A**, **Buffer** phases + warnings | ❌ | ✅ | ✅ |
| Dual-monitor **Stage Display** (Corner / ¼ / Half / Full) | ❌ | ✅ | ✅ |
| Inline **Speaker Queue** + CSV import + `● Ready` dots | ❌ | ✅ | ✅ |
| Real-time **Speaker Messages** (with flash & auto-clear) | ❌ | ✅ | ✅ |
| **SSE + `endsAt`** Web Mirror (zero 4Hz polling load) | ❌ | ✅ | ✅ |
| Built-in **Pinggy SSH** & **Cloudflare** (Quick & Named) tunnels | ❌ | N/A | ✅ |
| Standalone Windows `.exe` (zero setup) | N/A | Varies | ✅ |

---

## Features

- **Drift-Free Phase Flow** — `READY` → `TALK` → `Q&A` → `BUFFER` → `DONE` powered by `time.monotonic()`, with independent **Talk Warn** and **Q&A Warn** thresholds, pulsing borders, overtime count-up, and optional chime alerts.
- **Projector-Ready High-Contrast UI** — Pure black canvas (`#000000`) with dynamic max-fill digits, countdown progress bar (`100% → 0%`) featuring halfway & warning ticks, and live `Started` / `Ends at` timestamps.
- **Dual-Monitor Stage Display (`D`)** — Clean speaker-only window with one-click presets (**Corner | ¼ | Half | Full**) that automatically resize and maximize digits to fill the window.
- **Inline Speaker Queue (`Q`)** — Add, edit, reorder, delete, clear, or import talks from CSV ([`sample_speakers.csv`](sample_speakers.csv)). Auto-saved locally to `timer_queue.json`, with live green **`● Ready`** presence dots when speakers open their personal link.
- **Live Speaker Messages (`S`)** — Broadcast short cues (e.g., *"Please speak closer to the mic"*, *"Wrap up"*) with one-click preset chips, optional banner flash, and 15-second auto-clear.
- **Event-Driven Web Mirror (`v0.2`)**
  - Built-in HTTP server (`port 8765`, ON by default) serving `/`, `/api/state`, and **`/api/events` (SSE)** with CORS enabled.
  - Clients sync via `ends_at_ms` + `server_now` clock offset and count down locally at 10Hz—**pushing updates only on real events** (Start, Pause, Next, Reset, ±30s, Message, Queue change).
  - Automatic 2s polling fallback if an SSE stream drops (status dot in top-left: 🟢 SSE · 🟠 polling · 🔴 reconnecting).
  - Real popup window resizing (**Corner / ¼ / Half / Full**), **Pop-out** Picture-in-Picture mode, and a built-in **Speaker Lobby** (`/?speaker=1`, `/?speaker=2`, ...).
- **Zero-Signup Public Tunnels**
  - **Pinggy (SSH):** Uses built-in Windows `ssh.exe` (`free.pinggy.io:443 -T`) — connects in ~1–2 seconds with no DNS delay (free tier: 60-minute tunnel limit).
  - **Cloudflare Quick Tunnel:** Free accountless `trycloudflare.com` URL (no fixed timeout; new subdomains may take 5–40s for DNS propagation).
  - **Cloudflare Named Tunnel (Optional Fixed URL):** Paste a Tunnel Token and custom domain URL (e.g., `https://timer.yourdomain.com`) in **Settings → Web Mirror** for a permanent, non-expiring URL across multi-day conferences.
- **Standalone GitHub Pages Viewer ([`docs/index.html`](docs/index.html))** — Static frontend supporting `?api=https://<tunnel-url>&speaker=1`. Hosted once by the repo owner; moderators and speakers need **zero GitHub accounts**.

---

## How It Works

```mermaid
flowchart LR
    M["Moderator PC (Conference Timer v0.2)"] --> S["Stage Display (HDMI / Monitor 2)"]
    M --> L["Local LAN Mirror (http://LAN-IP:8765)"]
    M --> T["Optional HTTPS Tunnel (Pinggy SSH / Cloudflare)"]
    T --> W["Remote Speaker Browser (/?speaker=1)"]
    T --> G["GitHub Pages Viewer (docs/index.html?api=...)"]
```

---

## Quick Start

### Option A: Windows Standalone Executable (Recommended)
1. Download `ConferenceTimer_v0.2.exe` from the [Releases](https://github.com/Harry77j/conference-timer/releases) page.
2. Double-click to run—no Python or package installation required.

### Option B: Run from Source
Requires Python 3.10+ (standard library only, zero `pip install` needed).

```bash
git clone https://github.com/Harry77j/conference-timer.git
cd conference-timer
python timer_app.py
```

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Enter` / `Space` | Start or Pause (`Space` only outside text inputs) |
| `P` | Pause current phase (`TALK` / `Q&A` / `BUFFER`) |
| `Any Key` | Resume when paused (ignores action shortcuts) |
| `N` / `R` | Next phase / Reset current timer |
| `=` / `-` | Adjust remaining time by `+30s` / `-30s` |
| `D` / `I` | Toggle Stage Display / floating Mini Timer |
| `S` | Focus speaker message input |
| `Q` / `L` | Open Speaker Queue / Session Log |
| `H` / `F` | Clean Mode (hide controls) / Fullscreen |
| `M` / `T` | Mute chimes / Pin window on top |
| `Ctrl + ,` | Open Settings, Guide & About |
| `Esc` | Close popup or exit Clean Mode / Fullscreen |

---

## Speaker Queue CSV Format

Import talks in bulk from **Queue (`Q`) → Import CSV**. See [`sample_speakers.csv`](sample_speakers.csv):

```csv
title,talk_min,talk_warn_min,qa_min,qa_warn_min,buffer_min,link
```

---

## Web Mirror & Public Sharing

1. **Same Wi-Fi (LAN)** — Open the URL shown beside `Q&A` (e.g., `http://192.168.x.x:8765`). Speakers pick their talk in the lobby and automatically connect when the moderator starts their turn.
2. **External Networks (Different Wi-Fi / Mobile Data)**
   - Open **Settings (`Ctrl + ,`) → Web Mirror** and click **Pinggy (SSH)** (instant, 60-min free session) or **Cloudflare Tunnel** (Quick Tunnel or Named Tunnel with fixed URL).
   - Use **Copy All Links** inside **Queue (`Q`)** to copy the Lobby URL and every `/?speaker=<N>` link at once.
3. **GitHub Pages Viewer (Optional)**
   - On a public GitHub repo, enable **Settings → Pages → Source: `Deploy from a branch` → `main` / `/docs`**.
   - Share `https://<username>.github.io/<repo>/?api=https://<your-tunnel-url>`.
   - *Note:* Browsers block plain `http://` LAN IPs from HTTPS GitHub Pages (mixed content); always pass an `https://` tunnel URL.

---

## FAQ

**Do speakers or session chairs need a GitHub account?**  
No. GitHub Pages is deployed once by the repository owner. Anyone can open the `.exe` mirror URL directly or visit the hosted viewer link with zero login.

**Which tunnel should I pick for a multi-day conference?**  
Use **Cloudflare Named Tunnel** with your own domain (free, permanent URL, no timeout). If you have no domain, use **Cloudflare Quick Tunnel** (keep PC awake, start 5 min early to verify DNS) and keep **Pinggy (SSH)** as an instant backup.

**Does `timer_config.json` leak my Cloudflare Named Tunnel token to GitHub?**  
No. Both `timer_config.json` and `timer_queue.json` are excluded in [`.gitignore`](.gitignore) and stay strictly on your local machine.

**What happens if a speaker loses internet for a few seconds?**  
Because `v0.2` uses `endsAt`-based local countdown, their clock keeps running smoothly without freezing, and the browser automatically reconnects to `/api/events` (or falls back to 2s polling).

---

## Building from Source (Windows `.exe`)

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --name "ConferenceTimer_v0.2" "timer_app.py"
```

Output binary: `dist/ConferenceTimer_v0.2.exe`

---

## License

Released under the [MIT License](LICENSE).
