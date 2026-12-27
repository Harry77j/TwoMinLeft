<div align="center">

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"No speech shall run past breaks."*

**A free, simple timer for academic presentations, conferences, seminars, and moderated talks.**  
Works offline. No account. No subscription.

[![Version](docs/badges/version.svg)](https://github.com/Harry77j/TwoMinLeft/releases)
[![Free](docs/badges/free.svg)](LICENSE)
[![Platform](docs/badges/platform.svg)](#quick-start)
[![License: MIT](docs/badges/license.svg)](LICENSE)

**[⬇️ Download .exe (no install)](https://github.com/Harry77j/TwoMinLeft/releases/latest)** • **[Live Preview](https://harry77j.github.io/TwoMinLeft/)** • **[Visual Guide](docs/guide.md)**

[Quick Start](#quick-start) • [Features](#features) • [Shortcuts](#keyboard-shortcuts) • [Share With Speakers](#share-with-speakers)

</div>

<p align="center">
  <img src="docs/demo.gif" alt="TwoMinLeft demo: Ready, Talk, Warning, Live Message, Q&A, Stage Display, and Web Mirror" width="840">
</p>

---

## Why TwoMinLeft?

Built for session chairs, students, and professors who just need a reliable timer during a talk without paying for subscriptions or worrying about bad conference Wi-Fi.

- **100% free and open source** (no sign-up, no watermarks, no time limits).
- **Works offline** on a single laptop or with a second projector screen.
- **Big, clear numbers** on a pure black background so speakers can read it from across the room.

---

## Features

- **Talk, Q&A, and Buffer phases** with separate warning times, red overtime count-up, and optional chime alerts.
- **Second screen mode (`D`)** with one-click sizes: **Corner | ¼ | Half | Full**.
- **Speaker Queue (`Q`)** to line up talks, adjust times, import from CSV ([`sample_speakers.csv`](sample_speakers.csv)), and see a green dot when a speaker joins their link.
- **Short live messages (`S`)** such as *"Please speak closer to the mic"* or *"Wrap up"* with one-click buttons.
- **Share to any phone or laptop** on the same Wi-Fi, or over a free public link (Pinggy or Cloudflare) with smooth real-time updates.

---

## Quick Start

### Windows (no setup required)
1. Download `TwoMinLeft_v0.2.exe` from [Releases](https://github.com/Harry77j/TwoMinLeft/releases).
2. Double-click to open and start timing.

### From Python source (Python 3.10+, no extra packages)
```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python timer_app.py
```

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Enter` / `Space` | Start or Pause (`Space` works outside text boxes) |
| `P` | Pause |
| `Any Key` | Resume when paused |
| `N` / `R` | Next phase / Reset |
| `=` / `-` | Add or subtract 30 seconds |
| `D` / `I` | Open Stage Display / Mini Timer |
| `S` | Send a message to the speaker |
| `Q` / `L` | Open Speaker Queue / Session Log |
| `H` / `F` | Hide controls / Fullscreen |
| `M` / `T` | Mute chimes / Keep window on top |
| `Ctrl + ,` | Open Settings & Guide |
| `Esc` | Close popup or exit Fullscreen |

---

## Share With Speakers

1. **Same Wi-Fi:** Open the link shown next to `Q&A` (for example, `http://192.168.x.x:8765`). Speakers pick their talk and automatically switch to live view when you start.
2. **Different Wi-Fi or mobile data:** Open **Settings (`Ctrl + ,`)**, click **Pinggy (SSH)** (fast, 60-minute free link) or **Cloudflare Tunnel** (free, no fixed time limit), then click **Copy All Links** inside **Queue (`Q`)**.
3. **Optional custom domain:** If you already own a domain on Cloudflare, you can paste your Tunnel Token and URL in **Settings** for a permanent link. (Your token stays strictly on your PC.)

Speakers never need to install anything or create an account.

---

## Build the Windows `.exe`

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --name "TwoMinLeft_v0.2" "timer_app.py"
```

---

## License

[MIT License](LICENSE)
