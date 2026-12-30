# TwoMinLeft Guide

A simple visual guide for students, professors, and session chairs running a talk or seminar.

[← Back to README](../README.md)

**Sections:** [1. Play, Pause & Warning](#1-play-pause-and-warning) • [2. Speaker Queue](#2-speaker-queue-q) • [3. Live Messages](#3-live-messages-s) • [4. Stage Display](#4-stage-display-d) • [5. Session Log](#5-session-log-l) • [6. Share With Speakers](#6-share-with-speakers) • [7. Settings](#7-settings-ctrl--) • [Quick Tips](#quick-tips-for-smooth-sessions)

---

## 1. Play, Pause, and Warning

Set your **Talk**, **Talk Warn**, **Q&A**, and **Q&A Warn** minutes (or click a preset like `15+5` or `20+10`), then press **`Enter`** to start.

- **Running (Play):** Clean white digits with a shrinking progress bar and `Started` / `Ends at` times. The blue button becomes **Pause (`Enter`)**.
- **Paused (`Enter` or `P`):** Freezes the clock during **Talk**, **Q&A**, or **Buffer**. The button becomes **Resume (`Enter`)**. Press **`Enter`** (or any key) to resume.
- **Warning:** Digits, badge, and border turn **amber** at your warning time (and **red** during overtime).
- **Next Phase (`N`):** Moves cleanly through `TALK` → `Q&A` → `BUFFER` → next speaker.
- **Quick Adjust (`=` / `-`):** Add or subtract 30 seconds anytime while running.

### Running (Talk)
![TwoMinLeft running during a talk](images/01-talk-running.png)

### Paused (`Enter` to pause, any key to resume)
![TwoMinLeft paused](images/02-paused.png)

### Warning (amber cue before time ends)
![TwoMinLeft warning state](images/03-warning.png)

---

## 2. Speaker Queue (`Q`)

Press **`Q`** to build your list of talks ahead of time. Changes save automatically to your computer (`timer_queue.json`).

- **Add or edit inline:** Enter a speaker name and Talk / Q&A / Buffer times directly in the window.
- **Import CSV:** Load an entire session from a spreadsheet using [`sample_speakers.csv`](../sample_speakers.csv).
- **Reorder or remove:** Move talks up/down, delete a single row, or clear the whole list.
- **Copy All Links:** Copy the lobby link and every speaker's personal link (`?speaker=1`, `?speaker=2`, ...) in one click.
- **Presence dots:** A green dot appears next to a speaker when they open their mirror link.

![TwoMinLeft Speaker Queue window](images/05-speaker-queue.png)

---

## 3. Live Messages (`S`)

Press **`S`** to send a short, high-contrast note directly to the speaker without interrupting the talk out loud.

- Click a quick preset button: **Mic**, **Wrap Up**, **Next Slide**, **Slower**, or **Q&A**.
- Or type your own note and press **`Enter`**.
- Messages can optionally **flash** and **auto-clear after 15 seconds** (configurable in Settings).
- Click **Clear** to hide the banner right away.

![TwoMinLeft live speaker message banner](images/04-live-message.png)

---

## 4. Stage Display (`D`)

Press **`D`** to open a clean speaker-only clock for a projector, confidence monitor, or shared screen.

- No clutter, no moderator buttons, and no keyboard shortcut hints (`N to advance`, `Press Enter`, etc.): just the phase badge, massive digits, message banner, and countdown bar.
- One-click size presets at the top right: **Corner**, **¼**, **Half**, and **Full**.
- Digits automatically scale to stay as large and readable as possible at every size.
- Press **`T`** to keep the window pinned on top of slides or Zoom.

### Half / Full View
![TwoMinLeft Stage Display in Half size](images/06-stage-display.png)

### Corner View (compact overlay)
![TwoMinLeft Stage Display in Corner size](images/06b-stage-corner.png)

---

## 5. Session Log (`L`)

Press **`L`** to open **Completed Sessions** and review how each talk actually went.

- Every finished talk is recorded with its finish time, speaker name, actual Talk time vs planned Talk time, and actual Q&A time vs planned Q&A time.
- Click **Export CSV** to save the full session record for department reports or conference notes.
- Click **Clear Log** to wipe the list before starting a new session.
- Press **`Esc`** (or click **Close**) to dismiss the window safely without stopping the timer.

![TwoMinLeft Session Log window](images/08-session-log.png)

---

## 6. Share With Speakers

TwoMinLeft can show the live timer on any speaker's laptop or phone browser with no app install and no account needed.

| Option | Best for | Setup | Time limit |
| --- | --- | --- | --- |
| **Local (Same Wi-Fi)** | Same room or campus network | Built in (click **Local**) | None |
| **Online: Cloudflare** | Full-day conferences | Free `cloudflared` helper | No fixed limit |
| **Online: Pinggy** | Quick remote sharing | Uses built-in Windows `ssh.exe` | 60 min per link |

1. **Same Wi-Fi (`Local`):** Click **Local** in the bottom right of the main window to show a built-in offline QR code and URL. Speakers scan the QR code or open the link, pick their talk from the lobby, and switch to live view when you start.
2. **Different Wi-Fi or mobile data (`Online ▾`):** Click **Online ▾** in the bottom right and choose **Public Link (No time limit) - Cloudflare** or **Quick Link (60 min) - Pinggy**. When active, the button turns green (**● Online**); click it again to show the QR code, copy/open the link, or click **Stop Online**.
3. **Mobile friendly:** Phone views keep the screen awake (Screen Wake Lock), scale digits to fill both portrait and landscape screens, and automatically keep syncing even on strict mobile networks.
4. **Share personal links:** Inside **Queue (`Q`)**, click **Copy All Links** to copy the lobby link and every speaker's personal link (`?speaker=1`, `?speaker=2`, ...) in one click.

### Local QR Code (Same Wi-Fi, 100% offline)
Built-in QR code generated completely on your PC (no external QR websites). *(The example IP in this screenshot is masked.)*

![TwoMinLeft offline Local Wi-Fi QR code popup](images/09-local-qr.png)

### Option A: Pinggy (SSH)
Instant free public link using built-in Windows `ssh.exe` (no install, no signup, 60-minute limit per link). Click **Pinggy (SSH)**, wait a moment for the blue URL to appear, then click **Copy Public URL**.

![TwoMinLeft Settings with Pinggy SSH public link active](images/09-share-pinggy.png)

When speakers open a free Pinggy link for the first time, Pinggy shows a one-time notice page. Tell speakers to click **Enter site** to go straight into the TwoMinLeft **Speaker Lobby** and **Live Timer** shown below. *(The IP address in this screenshot is masked.)*

![Pinggy one-time warning page before entering TwoMinLeft](images/09b-pinggy-warning.png)

### Option B: Cloudflare Tunnel
Free public link with no fixed time limit. Unlike Pinggy, Cloudflare requires installing the separate `cloudflared` helper once (it is **not** bundled inside `TwoMinLeft.exe`):

- **Windows:** `winget install Cloudflare.cloudflared` (or place `cloudflared.exe` in the same folder as `TwoMinLeft_v0.1.3.exe`)
- **macOS:** `brew install cloudflared`
- **Direct download:** [Official Cloudflare `cloudflared` Downloads](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)

Then click **Cloudflare Tunnel**, wait about 5 to 15 seconds for DNS verification, and click **Copy Public URL**. For a permanent link across multiple conference days, paste your own Cloudflare **Token** and custom domain **URL** in the Named Tunnel row below (stored locally on your PC only).

![TwoMinLeft Settings with Cloudflare Tunnel public link active](images/10-share-cloudflare.png)

### What Speakers See in Their Browser

Whether they join over same Wi-Fi, Pinggy, or Cloudflare, speakers see the exact same clean web page with no app install or login needed.

1. **Speaker Lobby:** First, they pick their talk from the list (or choose **Stage View** to follow the active speaker).

![TwoMinLeft Speaker Lobby in web browser](images/11-web-lobby.png)

2. **Live Timer:** As soon as you start their turn, their browser switches automatically to the live countdown with a shrinking progress bar, phase badge, and size presets (**Corner**, **¼**, **Half**, **Full**, or **Pop-out**).

![TwoMinLeft Live Speaker Timer in web browser](images/12-web-live-timer.png)

---

## 7. Settings (`Ctrl + ,`)

Open **Settings** from the top menu bar (`Settings` or **`Ctrl + ,`**). It has three tabs:

- **General**
  - **Audio:** Turn chime alerts on/off and click **Sound Test** to check speaker volume before the session starts.
  - **Window & Stage Display:** Pin windows on top (`T`), toggle Clean Mode (`H`), open **Stage Display (`D`)**, or open the draggable **Mini Timer (`I`)**.
  - **Web Mirror:** Enable/disable the local mirror server, copy or open the LAN link, and start a free public link using **Pinggy (SSH)** or **Cloudflare Tunnel**.
  - **Named Tunnel (optional):** Paste a Cloudflare Tunnel Token and custom domain URL if you own a domain and want a permanent link across multiple days. Stored locally on your PC only.
  - **Queue & Speaker Messages:** Toggle auto-start after Buffer, message banner flash, and 15-second auto-clear.
- **Guide:** Built-in quick reference and full keyboard shortcut list.
- **About:** Current version (`v0.1.0`) and license details.

![TwoMinLeft Settings window](images/07-settings.png)

---

## Quick Tips for Smooth Sessions

- **No Wi-Fi needed:** The timer works completely offline. Only speaker link sharing uses the network.
- **Keep your laptop awake:** For long conference days, turn off sleep mode on the moderator laptop.
- **Check audio early:** Use **Settings → Sound Test** before the first speaker starts.
- **Safe `Esc` key:** Pressing **`Esc`** closes popups or exits fullscreen, and never accidentally quits the timer.

[← Back to README](../README.md)
