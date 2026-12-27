# Conference Timer `v0.2`

Zero-dependency Python `tkinter` timer built for academic conferences, seminars, and moderated talks. Runs offline-first with drift-free `time.monotonic()` timing, dual-monitor Stage Display, an inline Speaker Queue, and a low-latency **SSE + `endsAt` Web Mirror** (with optional **Pinggy SSH** / **Cloudflare Tunnel** public links and a **GitHub Pages** static viewer).

---

## Key Features

- **Drift-Free Phase Flow:** `READY` → `TALK` → `Q&A` → `BUFFER` → `DONE` with separate **Talk Warn** and **Q&A Warn** thresholds, visual border pulse, overtime count-up, and chime alerts.
- **High-Contrast Responsive UI:** Pure black projector-friendly canvas with dynamic max-fill digits, countdown progress bar (`100% → 0%`) with halfway & warning ticks, and live `Started` / `Ends at` timestamps.
- **Dual-Monitor Stage Display (`D`):** Clean speaker-only window with one-click size presets (**Corner | ¼ | Half | Full**) that automatically keep digits maximized.
- **Inline Speaker Queue (`Q`):** Build, reorder, edit, delete, clear, or import talks from CSV (`sample_speakers.csv`). Auto-saved locally to `timer_queue.json`, with live `● Ready` presence dots when speakers join the mirror lobby.
- **Real-Time Speaker Messages (`S`):** Broadcast short notes (e.g., `"Please speak closer to the mic"`) with quick preset chips, optional flash, and 15s auto-clear.
- **Event-Driven Web Mirror (`v0.2`):**
  - Built-in HTTP server (`port 8765`, ON by default) serving `/`, `/api/state`, and **`/api/events` (SSE)** with CORS enabled.
  - Clients synchronize via `ends_at_ms` + `server_now` clock offset and count down locally at 10Hz — **no continuous 4Hz polling load**.
  - Automatic 2s polling fallback if an SSE connection drops (status dot in top-left: green = SSE, amber = polling, red = reconnecting).
  - Real popup window resizing for **Corner / ¼ / Half / Full** + **Pop-out** Picture-in-Picture support + **Speaker Lobby** (`/?speaker=1`, `/?speaker=2`, ...).
- **Public Tunnel Options (Zero Signup):**
  - **Pinggy (SSH):** Uses built-in Windows `ssh.exe` (`free.pinggy.io:443`) — fast fallback with no DNS propagation wait (free tier: 60-minute tunnel limit).
  - **Cloudflare Quick Tunnel:** Uses `cloudflared` (system PATH or beside `.exe`). Note: newly generated `trycloudflare.com` subdomains can take 5–40s for DNS propagation; verify before sharing.
  - **Cloudflare Named Tunnel (Optional Fixed URL):** Paste a Tunnel Token and Public URL (e.g., `https://timer.yourdomain.com`) in **Settings → Web Mirror** for a permanent, no-expiration conference link. Leave blank to keep using free Quick Tunnel.
  - Main UI `Public (CF)` toggle and Queue `Copy All Links` button support whichever tunnel is active.
- **Standalone GitHub Pages Viewer (`docs/index.html`):** Static frontend supporting `?api=https://<tunnel-url>&speaker=1` (hosted once by the repo owner; end users and speakers need **no GitHub account**).

---

## Quick Start

### Option A: Standalone Windows Executable
Download `ConferenceTimer_v0.2.exe` from the **Releases** page and run it directly — no Python installation required.

### Option B: Run from Source
Requires Python 3.10+ (standard library only, no `pip install` needed).

```bash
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
| `D` / `I` | Toggle Stage Display / Mini Timer |
| `S` | Focus speaker message input |
| `Q` / `L` | Open Speaker Queue / Session Log |
| `H` / `F` | Clean Mode (hide controls) / Fullscreen |
| `M` / `T` | Mute chimes / Pin window on top |
| `Ctrl + ,` | Open Settings, Guide & About |
| `Esc` | Close popup or exit Clean Mode / Fullscreen |

---

## Speaker Queue CSV Format

See [`sample_speakers.csv`](sample_speakers.csv) for an example:

```csv
title,talk_min,talk_warn_min,qa_min,qa_warn_min,buffer_min,link
```

---

## Web Mirror & Public Sharing

1. **Same Wi-Fi (LAN):** Open the link shown beside `Q&A` (e.g., `http://192.168.x.x:8765`). Speakers pick their talk in the lobby and auto-connect when started.
2. **External Networks:**
   - Open **Settings (`Ctrl + ,`) → Web Mirror** and click **Pinggy (SSH)** or **Cloudflare Tunnel**, or use **Public (CF)** in the main bar / Queue window.
   - Copy individual links or click **Copy All Links** in Queue to share lobby + `/?speaker=<N>` links.
   - **Cloudflare DNS tip:** New `trycloudflare.com` URLs can temporarily show `DNS_PROBE_FINISHED_NXDOMAIN`. Wait a few seconds and reload, or switch to **Pinggy (SSH)**.
3. **GitHub Pages Viewer (Optional):**
   - On a public GitHub repo, enable **Settings → Pages → Source: `Deploy from a branch` → `main` / `/docs`**.
   - Share `https://<username>.github.io/<repo>/?api=https://<your-tunnel-url>`.
   - Note: HTTPS GitHub Pages browsers block plain `http://` LAN IPs (mixed content) — always pass an `https://` tunnel URL.

---

## Building the Windows Executable

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --name "ConferenceTimer_v0.2" "timer_app.py"
```

The standalone binary is created in `dist/ConferenceTimer_v0.2.exe`.

---

## License

Licensed under the [MIT License](LICENSE).
