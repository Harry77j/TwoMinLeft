<div align="center">

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"No speech shall run past breaks."*

**The zero-config, offline timer that keeps your presentation on track and your phone in sync.**  
100% free and open source. No account. No subscription.

[![Version](docs/badges/version.svg)](https://github.com/Harry77j/TwoMinLeft/releases)
[![Free](docs/badges/free.svg)](LICENSE)
[![Platform](docs/badges/platform.svg)](#quick-start)
[![License: MIT](docs/badges/license.svg)](LICENSE)

**[⬇️ Download .exe (no install)](https://github.com/Harry77j/TwoMinLeft/releases/latest)** • **[Live Preview](https://harry77j.github.io/TwoMinLeft/)** • **[Visual Guide](docs/guide.md)**

</div>

<p align="center">
  <img src="docs/demo.gif" alt="TwoMinLeft demo: Ready, Talk, Warning, Live Message, Q&A, Stage Display, and Web Mirror" width="840">
</p>

---

## Quick Start (3 steps)

1. Download **`TwoMinLeft_v0.2.exe`** from [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest).
2. Double-click to open (no install, no account, works completely offline).
3. Press **`Enter`** or **`Space`** to start timing.

> **Windows SmartScreen note:** Because this free open-source `.exe` is unsigned, Windows may show *"Windows protected your PC"* on first launch. Click **More info → Run anyway**.  
> **SHA256 (`TwoMinLeft_v0.2.exe`):** `B92435BDE91721DBBCC9D6A61C4D9F95382259190825CE8D951D487F624E1FDC`  
> Prefer not to run a prebuilt binary? Run directly from Python source (Python 3.10+, zero extra packages):
> ```bash
> git clone https://github.com/Harry77j/TwoMinLeft.git
> cd TwoMinLeft
> python timer_app.py
> ```

---

## Why TwoMinLeft?

Built for session chairs, students, and professors who just need a reliable timer during a talk without paying for subscriptions or worrying about bad conference Wi-Fi.

- **Offline first:** Runs entirely on your laptop with zero internet needed.
- **Big, clear numbers:** Pure black background, amber warning, red overtime, and optional chime alerts.
- **Second screen (`D`):** Clean speaker-only display with one-click sizes (**Corner | ¼ | Half | Full**).
- **Live messages (`S`):** Quietly show notes like *"Wrap up"* or *"Please speak closer to the mic"*.
- **Same Wi-Fi phone mirror (default):** Share directly over local Wi-Fi with **no internet and no external servers**.

---

## Privacy & Sharing (Local Default, Tunnels Optional)

- **Default mode (Offline / Same Wi-Fi LAN):** Your timer and speaker data stay strictly on your laptop and local network. No external servers, no telemetry, no account.
- **Optional external links (Opt-in only):** Only if speakers are on a *different* Wi-Fi or mobile data, you can opt in from **Settings (`Ctrl + ,`)** to start a temporary **Pinggy (SSH)** or **Cloudflare Tunnel** link. Note: strict university or corporate firewalls may block external tunnels; offline and local LAN modes always work without them.

<details>
<summary><b>Keyboard Shortcuts (15+ quick keys)</b></summary>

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

</details>

<details>
<summary><b>Speaker Queue & CSV Import (`Q`)</b></summary>

- Line up talks ahead of time, edit durations inline, and reorder speakers.
- Import an entire session from a spreadsheet using [`sample_speakers.csv`](sample_speakers.csv).
- See a green dot when a speaker opens their mirror link (`?speaker=1`, `?speaker=2`, ...).
- Click **Copy All Links** inside Queue (`Q`) to share links in one click.
- Full visual walkthrough: [docs/guide.md](docs/guide.md).

</details>

<details>
<summary><b>Share With Speakers (Opt-in Remote Tunnel Details)</b></summary>

1. **Same Wi-Fi (recommended, no internet):** Open the link shown next to `Q&A` (for example, `http://192.168.x.x:8765`). Speakers pick their talk and automatically switch to live view when you start.
2. **Different Wi-Fi or mobile data (opt-in):** Open **Settings (`Ctrl + ,`)**, click **Pinggy (SSH)** (fast, 60-minute free link) or **Cloudflare Tunnel** (free, no fixed time limit), then click **Copy All Links** inside **Queue (`Q`)**.
3. **Optional custom domain:** If you already own a domain on Cloudflare, you can paste your Tunnel Token and URL in **Settings** for a permanent link. Your token stays strictly on your PC (`timer_config.json`, gitignored).

Speakers never need to install anything or create an account.

</details>

<details>
<summary><b>Build the Windows `.exe` from source</b></summary>

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --name "TwoMinLeft_v0.2" "timer_app.py"
```

</details>

---

## License

[MIT License](LICENSE)
