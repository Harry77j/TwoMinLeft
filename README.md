<div align="center">

**English** | [한국어](README.ko.md)

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"No speech shall run past breaks."*

**The zero-config, offline timer that keeps your presentation on track and your phone in sync.**  
100% free and open source. No account. No subscription.

[![Version](docs/badges/version.svg)](https://github.com/Harry77j/TwoMinLeft/releases)
[![Free](docs/badges/free.svg)](LICENSE)
[![Platform](docs/badges/platform.svg)](#quick-start)
[![License: MIT](docs/badges/license.svg)](LICENSE)

**[▶ Open Web Timer (no install)](https://harry77j.github.io/TwoMinLeft/)** • **[⬇️ Windows .exe (optional)](#offline-desktop-app-optional-windows-exe)** • **[Visual Guide](docs/guide.md)**

</div>

<p align="center">
  <img src="docs/demo.gif" alt="TwoMinLeft demo: Ready, Talk, Warning, Live Message, Q&A, Stage Display, and Web Mirror" width="840">
</p>

---

## Quick Start (Zero Install)

1. Open **[harry77j.github.io/TwoMinLeft](https://harry77j.github.io/TwoMinLeft/)**.
2. Set custom **Talk** / **Q&A** minutes (or click a preset like `5+2`).
3. Press **`Enter`** or **`Space`** to start.

Works offline after the first load, and you can install it from your browser ("Add to Home Screen" / "Install app") as a PWA with zero security warnings.

---

## Offline Desktop App (Optional, Windows .exe)

Need dual-screen **Stage Display (`D`)**, a **Speaker Queue CSV (`Q`)**, **Live Messages (`S`)**, or **offline phone QR mirroring**?

1. Download **`TwoMinLeft_v0.1.1.exe`** from [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest).
2. Double-click to open (no install, no account, works completely offline).
3. Press **`Enter`** or **`Space`** to start timing.

**Core keys:** `Enter` Start/Pause • `N` Next • `D` Second screen • `S` Message

<details>
<summary>Seeing a Windows popup on first launch?</summary>

Because this free open-source `.exe` is unsigned, Windows may show a one-time notice. Click **More info → Run anyway**.

<p align="center">
  <img src="docs/images/smartscreen-steps.png" alt="Windows SmartScreen one-time steps: click More info, then click Run anyway" width="640">
</p>

</details>

### Option 2: Run on macOS (App Download or Python)

No install needed for the **[Web Timer](https://harry77j.github.io/TwoMinLeft/)**, which works on macOS Safari and Chrome (offline-capable PWA).

For the desktop app, download **`TwoMinLeft_macOS.zip`** from [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest), unzip it, and move `TwoMinLeft.app` to Applications. Because it is unsigned, right-click the app and choose **Open** on first launch.

Prefer Python? Run directly with Python 3.10+ (zero extra packages):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python3 timer_app.py
```

On macOS, `⌘ + ,` opens Settings. If tkinter is missing on Homebrew Python, run `brew install python-tk`.

---

## Why TwoMinLeft?

Built for session chairs, students, and professors who just need a reliable timer during a talk without paying for subscriptions or worrying about bad conference Wi-Fi.

- **Offline first:** Runs entirely on your laptop with zero internet needed.
- **Big, clear numbers:** Pure black background, amber warning, red overtime, and optional chime alerts.
- **Second screen (`D`):** Clean speaker-only display with one-click sizes (**Corner | ¼ | Half | Full**).
- **Live messages (`S`):** Quietly show notes like *"Wrap up"* or *"Please speak closer to the mic"*.
- **Phone view when you need it:** Follow the timer from your phone or share a link with speakers.

---

## Offline by Default (Optional Phone View)

Works 100% offline. Nothing leaves your laptop unless you turn on a phone link.

- **Same Wi-Fi (default):** Click **Local** in the bottom right to open an instant QR code and link for any phone or tablet on the same Wi-Fi. No internet and no external servers.
- **Different Wi-Fi or mobile data (optional, off by default):** Presenting on a laptop while watching from your phone on cellular? Click **Online ▾** in the bottom right to open a **temporary, session-only link** served directly from your laptop (no account, no cloud database, no data stored). It turns green (**● Online**) while active, keeps your phone screen awake, and is destroyed immediately when you click **Stop Online** or close the app.
- **Clean presenter views:** Stage Display (`D`) and phone links hide operator keyboard hints (like `N to advance` or `Press Enter to pause`) so speakers only see the clock, status, and your messages.

<details>
<summary><b>Keyboard Shortcuts</b></summary>

| Key | Action |
|---|---|
| `Enter` / `Space` | Start or Pause (`Space` works outside text boxes) |
| `P` | Pause (optional alias) |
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
<summary><b>Advanced: Remote Link Options (Different Wi-Fi / Mobile Data)</b></summary>

If speakers or your phone are on a different network than your laptop, click **Online ▾** in the bottom right (or open **Settings (`Ctrl + ,`)**) and pick one of these optional tools:

1. **Public Link (No time limit) - Cloudflare:** Free link with no fixed time limit.
2. **Quick Link (60 min) - Pinggy:** Fast setup, 60-minute free link.
3. **Optional custom domain:** If you already own a domain on Cloudflare, you can paste your Tunnel Token and URL in **Settings** for a permanent link. Your token stays strictly on your PC (`timer_config.json`, gitignored).

Note: Strict university or corporate networks may block external links. Offline mode and same-Wi-Fi sharing always work without them. Speakers never need to install anything or create an account.

</details>

<details>
<summary><b>Verify Checksum (SHA256) or Run From Python Source</b></summary>

**SHA256 (`TwoMinLeft_v0.1.1.exe`):**  
`FD0CF36FA8360F71E02085CA282EEE87BF00EC38A327585A6666496D63D8B12C`

Prefer not to run a prebuilt binary? Run directly from Python source (Python 3.10+, zero extra packages):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python timer_app.py
```

Build the Windows `.exe` yourself:

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --icon "docs\twominleft.ico" --add-data "docs\twominleft.ico;." --name "TwoMinLeft_v0.1.1" "timer_app.py"
```

</details>

---

## License

[MIT License](LICENSE)
