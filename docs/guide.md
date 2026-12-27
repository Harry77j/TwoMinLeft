# TwoMinLeft Guide

A simple visual guide for students, professors, and session chairs running a talk or seminar.

[← Back to README](../README.md)

---

## 1. Basic Timer Flow

Set your **Talk**, **Talk Warn**, **Q&A**, and **Q&A Warn** minutes (or click a preset like `15+5` or `20+10`), then press **`Enter`**.

- The screen stays **white** during normal time.
- Turns **amber** at your warning time.
- Turns **red** and counts up (`-00:05`) during overtime.
- Press **`N`** to move to **Q&A** or **Buffer** (transition time before the next speaker).
- Press **`P`** to pause, and **any key** to resume.

![Basic timer flow: Ready, Talk, Warning, Overtime, Q&A, Buffer](gifs/basic-flow.gif)

---

## 2. Speaker Queue and Live Messages

Press **`Q`** to build your list of speakers ahead of time. Everything saves automatically to your computer (`timer_queue.json`).

- **Add / edit inline:** Type a speaker name and times, then add or update rows directly in the window.
- **Import CSV:** Load a full session from a spreadsheet using [`sample_speakers.csv`](../sample_speakers.csv).
- **Reorder or clean up:** Move talks up/down, delete a single row, or clear the list.
- **Send short cues (`S`):** Click a quick chip like *"Please speak closer to the mic"* or *"Please wrap up shortly"*, or type your own note and press **`Enter`**.

![Speaker Queue and Live Messages](gifs/queue-and-msg.gif)

---

## 3. Second Screen (Stage Display)

Press **`D`** to open a clean speaker-only clock for a projector or second monitor.

- Pick a size preset with one click: **Corner**, **¼**, **Half**, or **Full**.
- Digits automatically scale to stay as large and readable as possible at every size.
- Press **`T`** to keep the window pinned above slides or Zoom.

![Stage Display size presets: Corner, 1/4, Half](gifs/stage-and-presets.gif)

---

## 4. Share With Speakers (Same Wi-Fi or Remote)

TwoMinLeft can show the live timer on any speaker's laptop or phone browser with no app install and no account needed.

1. **Same Wi-Fi:** Open the link shown next to `Q&A` (for example, `http://192.168.x.x:8765`). Speakers pick their talk from the lobby and automatically connect when you start.
2. **Different Wi-Fi or mobile data:**
   - Press **`Ctrl + ,`** to open **Settings**.
   - Click **Pinggy (SSH)** for an instant free link (60-minute limit), or **Cloudflare Tunnel** for a free link with no fixed time limit.
   - Inside **Queue (`Q`)**, click **Copy All Links** to share the lobby URL and each speaker's personal link (`?speaker=1`, `?speaker=2`, ...).
3. **Optional custom domain:** If you already own a domain on Cloudflare, you can enter your Tunnel Token and URL in **Settings** for a permanent link that stays the same across a multi-day conference. Your token is saved only on your computer.

![Sharing Web Mirror from Settings and Queue](gifs/share-mirror.gif)

---

## Quick Tips for Smooth Sessions

- **No Wi-Fi needed:** The timer works completely offline. Only speaker link sharing uses the network.
- **Keep your laptop awake:** For long conference days, turn off sleep mode on the moderator laptop.
- **Keyboard rescue:** Press **`=`** or **`-`** anytime to add or remove 30 seconds smoothly while a talk is running.
- **Safe `Esc` key:** Pressing **`Esc`** closes popups or exits fullscreen, and never accidentally quits the timer.

[← Back to README](../README.md)
