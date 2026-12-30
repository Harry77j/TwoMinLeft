"""Conference & Presentation Timer Pro.

Zero-dependency Python tkinter timer built for academic conferences,
seminars, and moderated talks. Uses time.monotonic() for drift-free
timing and a custom Canvas progress bar for crisp, theme-independent UI.
"""

from __future__ import annotations

import csv
import ctypes
import json
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk
from typing import Callable
from urllib.parse import parse_qs, urlparse

if sys.platform.startswith("win"):
    from ctypes import wintypes
else:
    wintypes = None  # type: ignore[assignment]

try:
    import winsound  # type: ignore[import-not-found]
except ImportError:
    winsound = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Color Palette (High-Contrast Black Conference Theme)
# ---------------------------------------------------------------------------
BG_MAIN = "#000000"           # pure black for maximum projector contrast
BG_CARD = "#0D0D0D"           # subtle elevated dark bar
BG_INPUT = "#1A1A1A"
BG_TRACK = "#1A1A1A"
BORDER = "#303030"
TEXT_PRIMARY = "#FFFFFF"      # crisp pure white
TEXT_SECONDARY = "#E5E5E5"
TEXT_MUTED = "#B3B3B3"

COLOR_READY = "#38BDF8"       # sky blue
COLOR_NORMAL = "#10B981"      # emerald
COLOR_WARN = "#F59E0B"        # amber
COLOR_WARN_SOFT = "#FDE68A"   # soft amber pulse
COLOR_URGENT = "#EF4444"      # rose red
COLOR_URGENT_SOFT = "#FCA5A5" # soft red pulse
COLOR_DONE = "#22C55E"        # green
COLOR_BUFFER = "#A855F7"      # violet for speaker transition buffer
COLOR_ACCENT = "#6366F1"      # indigo
COLOR_MSG_BG = "#FACC15"      # bright high-contrast yellow for speaker message banner
COLOR_MSG_BG_ALT = "#FEF08A"  # soft yellow pulse for flashing speaker message
COLOR_BTN = "#222222"
COLOR_BTN_HOVER = "#363636"
COLOR_BTN_PRIMARY = "#2563EB"
COLOR_BTN_PRIMARY_HOVER = "#1D4ED8"
COLOR_BTN_DANGER = "#991B1B"
COLOR_BTN_DANGER_HOVER = "#B91C1C"

UI_FONT = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
MONO_FONT = "Consolas" if sys.platform.startswith("win") else "Courier"
# Clean wide bold non-slashed display font for huge conference clock
DISPLAY_FONT_CANDIDATES = ("Segoe UI", "Arial", "Helvetica", "Bahnschrift")

APP_VERSION = "v0.1.3"
APP_TITLE = f"TwoMinLeft {APP_VERSION}"
APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
CONFIG_PATH = APP_DIR / "timer_config.json"
QUEUE_PATH = APP_DIR / "timer_queue.json"
WEB_MIRROR_PORT = 8765


def get_local_ip() -> str:
    """Return the active LAN IPv4 address for Web Mirror links (no external traffic sent)."""
    sock: socket.socket | None = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = str(sock.getsockname()[0])
        return ip if ip else "127.0.0.1"
    except OSError:
        return "127.0.0.1"
    finally:
        if sock is not None:
            sock.close()


_MODERATOR_HINT_RE = re.compile(
    r"^(?:press\b|[nrmp]\s+to\b|space\b|enter\b)",
    re.IGNORECASE,
)


def _strip_moderator_hints(raw_summary: str) -> str:
    """Remove operator-only keyboard shortcut hints from presenter-facing views."""
    parts: list[str] = []
    for p in raw_summary.split("•"):
        text = re.sub(r"\s*\(Press\s+[^)]*\)", "", p, flags=re.IGNORECASE).strip()
        if not text or _MODERATOR_HINT_RE.match(text):
            continue
        parts.append(text)
    return "  •  ".join(parts)


WEB_MIRROR_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>TwoMinLeft Mirror</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; overscroll-behavior: none; }
  body {
    position: fixed; inset: 0;
    background: #000; color: #fff;
    font-family: "Segoe UI", Arial, Helvetica, sans-serif;
    height: 100vh; height: 100dvh; overflow: hidden; display: flex; flex-direction: column;
    justify-content: space-between; align-items: center;
    padding: max(42px, calc(env(safe-area-inset-top) + 34px)) max(14px, env(safe-area-inset-right)) max(14px, calc(env(safe-area-inset-bottom) + 10px)) max(14px, env(safe-area-inset-left));
    border: 4px solid #000; transition: border-color 0.2s;
  }
  .toolbar {
    position: fixed; top: 10px; right: 10px; display: flex; gap: 5px; z-index: 20; flex-wrap: wrap; justify-content: flex-end;
  }
  .left-toolbar {
    position: fixed; top: 10px; left: 10px; display: flex; gap: 6px; z-index: 20;
  }
  .toolbar button, .left-toolbar button {
    background: #1a1a1a; color: #d4d4d4; border: 1px solid #303030;
    border-radius: 6px; padding: 5px 9px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .toolbar button:hover, .left-toolbar button:hover { background: #303030; color: #fff; }
  .toolbar button.active { background: #38bdf8; color: #000; border-color: #38bdf8; }
  #lobby {
    position: fixed; inset: 0; z-index: 30;
    background: rgba(0, 0, 0, 0.96);
    display: none; flex-direction: column; align-items: center;
    padding: 48px 20px 28px; overflow-y: auto;
  }
  #lobby.show { display: flex; }
  .lobby-inner { width: 100%; max-width: 680px; display: flex; flex-direction: column; gap: 14px; }
  .lobby-head h1 { font-size: clamp(20px, 5vw, 32px); font-weight: 800; color: #fff; }
  .lobby-head p { margin-top: 6px; color: #a3a3a3; font-size: 13px; line-height: 1.45; }
  .lobby-stage-btn {
    width: 100%; background: #1e293b; color: #e2e8f0; border: 1px solid #334155;
    border-radius: 10px; padding: 12px 14px; font-size: 14px; font-weight: 700; gap: 8px;
    cursor: pointer; text-align: left; display: flex; justify-content: space-between; align-items: center;
  }
  .lobby-stage-btn:hover { background: #273549; border-color: #38bdf8; }
  .lobby-list { display: flex; flex-direction: column; gap: 8px; width: 100%; }
  .lobby-item {
    width: 100%; max-width: 100%; background: #0f0f0f; color: #fff; border: 1px solid #2a2a2a;
    border-radius: 10px; padding: 12px 14px; cursor: pointer;
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    text-align: left; transition: border-color 0.15s, background 0.15s; overflow: hidden;
  }
  .lobby-item:hover { background: #1a1a1a; border-color: #38bdf8; }
  .lobby-item.live { border-color: #22c55e; background: #07190f; }
  .lobby-item.upnext { border-color: #a855f7; }
  .lobby-item.done { opacity: 0.55; }
  .lobby-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1 1 auto; }
  .lobby-num {
    font-size: 13px; font-weight: 800; color: #94a3b8;
    background: #1a1a1a; border-radius: 6px; padding: 4px 8px; flex-shrink: 0;
  }
  .lobby-title { font-size: 16px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .lobby-dur { font-size: 12px; color: #9ca3af; margin-top: 2px; }
  .lobby-badges { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .pill {
    font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
    letter-spacing: 0.03em; white-space: nowrap;
  }
  .pill-live { background: #22c55e; color: #000; }
  .pill-next { background: #a855f7; color: #fff; }
  .pill-wait { background: #312e81; color: #c7d2fe; }
  .pill-done { background: #1f2937; color: #9ca3af; }
  .pill-online { background: #052e16; color: #4ade80; border: 1px solid #166534; }
  #turnToast {
    position: fixed; top: 10px; left: 50%; transform: translateX(-50%);
    background: #22c55e; color: #000; padding: 5px 16px; border-radius: 999px;
    font-size: 12px; font-weight: 800; letter-spacing: 0.04em;
    display: none; z-index: 25;
  }
  #title { font-size: clamp(18px, 3vw, 34px); font-weight: 700; color: #e5e5e5; margin-bottom: 10px; text-align: center; }
  #badges { display: flex; flex-direction: column; align-items: center; gap: 6px; min-height: 76px; }
  #phase {
    padding: 6px 26px; border-radius: 6px; font-size: clamp(18px, 3vw, 30px);
    font-weight: 800; letter-spacing: 0.04em; background: #38bdf8; color: #000;
  }
  #status {
    padding: 3px 16px; border-radius: 4px; font-size: clamp(12px, 1.8vw, 18px);
    font-weight: 800; display: none;
  }
  #msg {
    margin: 10px 0 4px; padding: 10px 24px; border-radius: 6px;
    background: #facc15; color: #000; font-size: clamp(16px, 2.8vw, 30px);
    font-weight: 800; text-align: center; max-width: 92vw; display: none;
  }
  #msg.flash { animation: msgpulse 0.9s infinite alternate; }
  @keyframes msgpulse { from { background: #facc15; } to { background: #fef08a; } }
  #clock {
    font-size: clamp(44px, min(33vw, 72vh), 520px); font-weight: 800; line-height: 0.88;
    font-variant-numeric: tabular-nums; margin: 0; letter-spacing: -0.02em;
    text-align: center; width: 100%; flex: 1; min-height: 0; overflow: hidden;
    display: flex; align-items: center; justify-content: center; white-space: nowrap;
  }
  .bottom { width: min(94vw, 1280px); flex-shrink: 0; margin-top: 6px; }
  .meta { display: flex; justify-content: space-between; font-size: clamp(12px, 1.6vw, 18px); color: #e5e5e5; margin-bottom: 6px; gap: 12px; }
  .track { position: relative; width: 100%; height: clamp(18px, 4.5vh, 34px); background: #1a1a1a; border: 1px solid #303030; overflow: hidden; flex-shrink: 0; }
  #bar { height: 100%; width: 100%; background: #38bdf8; transition: width 0.1s linear; }
  #halfTick { position: absolute; top: 0; bottom: 0; left: 50%; width: 1px; border-left: 1px dashed #64748b; display: none; pointer-events: none; }
  #warnTick { position: absolute; top: 0; bottom: 0; width: 2px; background: #f59e0b; display: none; pointer-events: none; }
  #summary { text-align: center; margin-top: 6px; font-size: clamp(12px, 1.7vw, 19px); color: #b3b3b3; }
  body.size-corner { padding: 32px 10px 8px; justify-content: space-between; align-items: stretch; }
  body.size-corner #title, body.size-corner .meta, body.size-corner #summary, body.size-corner .left-toolbar { display: none; }
  body.size-corner #badges { position: fixed; top: 6px; left: 8px; flex-direction: row; min-height: auto; gap: 4px; margin: 0; z-index: 5; }
  body.size-corner #phase { font-size: 11px; padding: 2px 8px; }
  body.size-corner #status { font-size: 10px; padding: 2px 7px; }
  body.size-corner #clock { flex: 1; min-height: 0; overflow: hidden; display: flex; align-items: center; justify-content: center; font-size: clamp(32px, min(35vw, 72vh), 320px); margin: 0; line-height: 0.86; }
  body.size-corner #msg { font-size: 12px; padding: 3px 8px; margin: 2px auto; max-width: 96vw; flex-shrink: 0; }
  body.size-corner .bottom { width: 100%; flex-shrink: 0; margin-top: 6px; }
  body.size-corner .track { height: clamp(14px, 5.5vh, 28px); }
  body.size-quarter { padding: 34px 14px 12px; justify-content: space-between; align-items: center; }
  body.size-quarter #title { font-size: clamp(13px, 2vw, 22px); margin-bottom: 2px; text-align: center; }
  body.size-quarter #badges { flex-direction: row; min-height: auto; gap: 8px; margin-bottom: 2px; justify-content: center; }
  body.size-quarter #phase { font-size: clamp(12px, 1.8vw, 20px); padding: 3px 14px; }
  body.size-quarter #status { font-size: clamp(11px, 1.4vw, 15px); padding: 2px 10px; }
  body.size-quarter #clock { flex: 1; display: flex; align-items: center; justify-content: center; font-size: clamp(44px, min(34vw, 74vh), 420px); margin: 0; line-height: 0.86; }
  body.size-quarter #msg { font-size: clamp(12px, 1.8vw, 20px); padding: 4px 12px; margin: 2px auto; max-width: 92vw; }
  body.size-quarter .bottom { width: 100%; }
  body.size-quarter .meta { font-size: clamp(11px, 1.3vw, 14px); }
  body.size-quarter .track { height: clamp(16px, 5vh, 30px); }
  body.size-quarter #summary { font-size: clamp(11px, 1.3vw, 14px); }
  body.size-half #clock { font-size: clamp(56px, min(34vw, 74vh), 480px); }
  body.size-half .bottom { width: min(94vw, 1280px); }
  body.mini { padding: 10px; justify-content: space-between; align-items: stretch; }
  body.mini #title, body.mini .meta, body.mini #summary, body.mini .left-toolbar { display: none; }
  body.mini #badges { flex-direction: row; min-height: auto; gap: 6px; margin-bottom: 2px; justify-content: center; }
  body.mini #phase { font-size: 12px; padding: 2px 10px; }
  body.mini #status { font-size: 11px; padding: 2px 8px; }
  body.mini #clock { flex: 1; display: flex; align-items: center; justify-content: center; font-size: clamp(32px, min(35vw, 78vh), 320px); margin: 0; line-height: 0.86; }
  body.mini #msg { font-size: 12px; padding: 4px 10px; margin: 2px auto; }
  body.mini .bottom { width: 100%; }
  body.mini .track { height: clamp(10px, 5vh, 22px); }
  @media (max-width: 520px), (max-height: 320px) {
    body { padding: max(46px, calc(env(safe-area-inset-top) + 38px)) 6px max(16px, calc(env(safe-area-inset-bottom) + 12px)); }
    .toolbar button, .left-toolbar button { padding: 4px 8px; font-size: 11px; }
    #title { font-size: 16px; margin-bottom: 4px; }
    .meta, #summary { font-size: 11px; }
    #badges { flex-direction: row; min-height: auto; gap: 6px; margin-bottom: 2px; }
    #phase { font-size: clamp(12px, 3.4vw, 16px); padding: 3px 12px; }
    #status { font-size: clamp(10px, 2.8vw, 13px); padding: 2px 8px; }
    #clock { width: 100%; flex: 1 1 auto; min-height: 0; margin: 4px 0; display: flex; align-items: center; justify-content: center; }
    .bottom { width: 100%; flex: 0 0 auto; margin-top: 6px; padding: 0 6px; }
    .track { height: 18px; }
  }
  @media (hover: none) and (pointer: coarse) {
    #szCorner, #szQuarter, #szHalf, #pipBtn { display: none !important; }
  }
  @media (orientation: landscape) and (max-height: 500px) {
    body {
      padding: max(8px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right)) max(8px, env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left));
      justify-content: space-between;
    }
    .toolbar button, .left-toolbar button { padding: 3px 8px; font-size: 11px; }
    #title { font-size: 14px; margin-bottom: 1px; }
    #badges { flex-direction: row; min-height: auto; gap: 6px; margin-bottom: 0; }
    #phase { font-size: 12px; padding: 2px 10px; }
    #status { font-size: 11px; padding: 2px 8px; }
    #msg { font-size: 13px; padding: 3px 10px; margin: 2px auto 0; }
    #clock { width: 100%; flex: 1 1 auto; min-height: 0; margin: 0; display: flex; align-items: center; justify-content: center; }
    .bottom { width: 100%; flex: 0 0 auto; margin-top: 2px; }
    .meta, #summary { font-size: 10.5px; }
    .track { height: 12px; margin: 3px 0; }
  }
</style>
</head>
<body>
<div class="left-toolbar">
  <span id="syncDot" title="Live sync status" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#f59e0b;margin-right:2px;flex-shrink:0;"></span>
  <button id="speakersBtn" style="display:none" title="Choose your talk from queue">Speakers</button>
</div>
<div class="toolbar">
  <button id="szCorner" title="Small corner layout">Corner</button>
  <button id="szQuarter" title="Quarter screen layout">¼</button>
  <button id="szHalf" title="Half screen layout">Half</button>
  <button id="szFull" title="Full layout">Full</button>
  <button id="pipBtn" style="display:none" title="Pop out floating window">Pop-out</button>
</div>
<div id="lobby">
  <div class="lobby-inner">
    <div class="lobby-head">
      <h1>TwoMinLeft — Speaker Lobby</h1>
      <p>Select your talk below to stand by. Your screen will automatically connect to the live timer as soon as the moderator starts your turn.</p>
    </div>
    <button id="stageViewBtn" class="lobby-stage-btn">
      <span>Stage View (Follow Active Speaker)</span>
      <span class="pill pill-live" id="stageNowPill">LIVE</span>
    </button>
    <div id="lobbyList" class="lobby-list"></div>
  </div>
</div>
<div id="turnToast">CONNECTED • YOUR TURN</div>
<div id="title"></div>
<div id="badges">
  <div id="phase">READY</div>
  <div id="status"></div>
</div>
<div id="msg"></div>
<div id="clock">00:00</div>
<div class="bottom">
  <div class="meta"><span id="meta"></span><span id="end"></span></div>
  <div class="track"><div id="bar"></div><div id="halfTick"></div><div id="warnTick"></div></div>
  <div id="summary"></div>
</div>
<script>
const $ = id => document.getElementById(id);
const urlSpk = parseInt(new URLSearchParams(location.search).get('speaker') || '0', 10);
const savedMode = sessionStorage.getItem('ct_mode') || '';
const savedSpk = parseInt(sessionStorage.getItem('ct_speaker') || '0', 10);
let selectedSpeaker = urlSpk > 0 ? urlSpk : (savedSpk > 0 ? savedSpk : 0);
let viewMode = urlSpk > 0 ? 'speaker' : (savedMode || '');
let lobbyOpen = false;
let wasMyTurn = false;
let lastLobbySig = '';
let toastTimer = null;

const fmtWait = sec => {
  const s = Math.max(0, Math.round(sec || 0));
  const m = Math.floor(s / 60), r = s % 60;
  return m >= 60 ? `${Math.floor(m/60)}h ${String(m%60).padStart(2,'0')}m` : `${String(m).padStart(2,'0')}:${String(r).padStart(2,'0')}`;
};
const esc = t => String(t || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const selectSpeaker = num => {
  selectedSpeaker = num;
  viewMode = 'speaker';
  lobbyOpen = false;
  wasMyTurn = false;
  sessionStorage.setItem('ct_mode', 'speaker');
  sessionStorage.setItem('ct_speaker', String(num));
  history.replaceState(null, '', `/?speaker=${num}`);
  $('lobby').classList.remove('show');
  connectStream();
};
const selectStage = () => {
  selectedSpeaker = 0;
  viewMode = 'stage';
  lobbyOpen = false;
  wasMyTurn = false;
  sessionStorage.setItem('ct_mode', 'stage');
  sessionStorage.removeItem('ct_speaker');
  history.replaceState(null, '', '/');
  $('lobby').classList.remove('show');
  connectStream();
};
const renderLobby = s => {
  const q = Array.isArray(s.queue) ? s.queue : [];
  $('stageNowPill').textContent = s.active_index > 0 ? `#${s.active_index} • ${s.time}` : (s.phase || 'READY');
  const sig = JSON.stringify([s.active_index, q.map(it => [it.num, it.title, it.done, it.online, Math.floor((it.est_wait_sec || 0) / 5)])]);
  if (sig === lastLobbySig) return;
  lastLobbySig = sig;
  const list = $('lobbyList');
  list.innerHTML = q.map(it => {
    const isLive = s.active_index === it.num;
    const isNext = s.active_index > 0 && it.num === s.active_index + 1 && !it.done;
    const cls = isLive ? 'live' : (it.done ? 'done' : (isNext ? 'upnext' : ''));
    const statusPill = isLive
      ? '<span class="pill pill-live">● LIVE</span>'
      : it.done
        ? '<span class="pill pill-done">✓ DONE</span>'
        : isNext
          ? `<span class="pill pill-next">UP NEXT • ~${fmtWait(it.est_wait_sec)}</span>`
          : `<span class="pill pill-wait">WAIT ~${fmtWait(it.est_wait_sec)}</span>`;
    const onlinePill = it.online ? '<span class="pill pill-online">READY</span>' : '';
    const dur = `${it.talk_min || '?'}m talk` + (it.qa_min && it.qa_min !== '0' ? ` + ${it.qa_min}m Q&A` : '');
    return `<button class="lobby-item ${cls}" data-num="${it.num}">
      <div class="lobby-left">
        <span class="lobby-num">#${String(it.num).padStart(2,'0')}</span>
        <div style="min-width:0">
          <div class="lobby-title">${esc(it.title)}</div>
          <div class="lobby-dur">${esc(dur)}</div>
        </div>
      </div>
      <div class="lobby-badges">${onlinePill}${statusPill}</div>
    </button>`;
  }).join('');
  list.querySelectorAll('.lobby-item').forEach(btn => {
    btn.onclick = () => selectSpeaker(parseInt(btn.dataset.num, 10));
  });
};
const showTurnToast = () => {
  const el = $('turnToast');
  el.style.display = 'block';
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.style.display = 'none'; }, 3500);
};
const apiBase = (new URLSearchParams(location.search).get('api') || '').replace(/\\/+$/, '');
const apiUrl = path => `${apiBase}${path}`;
let lastState = null;
let clockOffsetMs = 0;
let sseSource = null;
let pollTimer = null;
let usingSse = false;
let lastEventAt = 0;
const setSyncDot = (color, title) => {
  const dot = $('syncDot');
  if (!dot) return;
  dot.style.background = color;
  dot.title = title;
};
const fmtClockLocal = sec => {
  const neg = sec < 0;
  let total = Math.floor(Math.abs(sec));
  if (!neg && sec > 0 && total === 0) total = sec > 0.05 ? 1 : 0;
  const mins = Math.floor(total / 60), s = total % 60;
  const hrs = Math.floor(mins / 60), m = mins % 60;
  const prefix = (neg && total > 0) ? '-' : '';
  return hrs > 0
    ? `${prefix}${hrs}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`
    : `${prefix}${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
};
const computeLiveRem = s => {
  if (!s) return 0;
  if (s.is_running && typeof s.ends_at_ms === 'number') {
    const estNow = Date.now() + clockOffsetMs;
    return (s.ends_at_ms - estNow) / 1000;
  }
  return (typeof s.remaining_sec === 'number') ? s.remaining_sec : 0;
};
const applyState = (s, isFresh = false) => {
  if (!s) return;
  if (isFresh) {
    lastState = s;
    if (typeof s.server_now === 'number') {
      clockOffsetMs = s.server_now - Date.now();
    }
  }
  const q = Array.isArray(s.queue) ? s.queue : [];
  $('speakersBtn').style.display = q.length > 0 ? 'inline-block' : 'none';
  if (q.length > 0 && viewMode === '' && selectedSpeaker === 0) {
    lobbyOpen = true;
  }
  if (lobbyOpen && q.length > 0) {
    renderLobby(s);
    $('lobby').classList.add('show');
  } else {
    $('lobby').classList.remove('show');
  }
  if (s.message) {
    $('msg').style.display = 'block';
    $('msg').textContent = s.message;
    $('msg').className = s.message_flash ? 'flash' : '';
  } else {
    $('msg').style.display = 'none';
  }
  const liveRem = computeLiveRem(s);
  const deltaRem = (typeof s.remaining_sec === 'number') ? (liveRem - s.remaining_sec) : 0;
  if (viewMode === 'speaker' && selectedSpeaker > 0 && q.length >= selectedSpeaker) {
    const me = q[selectedSpeaker - 1];
    if (s.active_index !== selectedSpeaker) {
      wasMyTurn = false;
      $('title').textContent = `#${me.num}  •  ${me.title}`;
      $('status').style.display = 'none';
      if (me.done) {
        $('phase').textContent = 'DONE';
        $('phase').style.background = '#22c55e';
        $('phase').style.color = '#000';
        $('clock').textContent = '00:00';
        $('clock').style.color = '#22c55e';
        $('meta').textContent = 'Your session has finished';
        $('end').textContent = '';
        $('summary').textContent = 'Thank you for presenting.';
        $('bar').style.width = '100%';
        $('bar').style.background = '#22c55e';
        document.body.style.borderColor = '#22c55e';
      } else {
        const upNext = s.active_index > 0 && selectedSpeaker === s.active_index + 1;
        const liveWait = Math.max(0, (me.est_wait_sec || 0) + (s.is_running ? deltaRem : 0));
        $('phase').textContent = upNext ? 'UP NEXT' : 'WAITING';
        $('phase').style.background = upNext ? '#a855f7' : '#6366f1';
        $('phase').style.color = '#fff';
        $('clock').textContent = fmtWait(liveWait);
        $('clock').style.color = '#fff';
        $('meta').textContent = 'Estimated wait until your turn';
        $('end').textContent = s.active_index > 0 ? `Now: #${s.active_index} (${s.is_running ? fmtClockLocal(liveRem) : s.time})` : 'Starting soon';
        $('summary').textContent = (s.title ? `Current speaker: ${s.title}  •  ` : '') + 'Auto-connects when moderator starts';
        $('bar').style.width = '0%';
        $('bar').style.background = upNext ? '#a855f7' : '#6366f1';
        document.body.style.borderColor = upNext ? '#a855f7' : '#312e81';
      }
      fitClock($('clock'), window);
      return;
    } else if (!wasMyTurn) {
      wasMyTurn = true;
      showTurnToast();
    }
  }
  $('title').textContent = s.title || '';
  $('phase').textContent = s.phase || 'READY';
  $('phase').style.background = s.phase_bg || '#38bdf8';
  $('phase').style.color = s.phase_fg || '#000';

  const dur = (typeof s.phase_duration === 'number') ? s.phase_duration : 0;
  const warnSec = (typeof s.warn_sec === 'number') ? s.warn_sec : 0;
  const isPhaseTimed = (s.phase_key === 'TALK' || s.phase_key === 'Q&A' || s.phase_key === 'BUFFER');
  let displayClock = s.time || '00:00';
  let displayClockColor = s.time_color || '#fff';
  let barRatio = (typeof s.ratio === 'number') ? s.ratio : 1;
  let barColor = s.bar_color || '#38bdf8';
  let borderColor = s.border_color || '#000';
  let statusText = s.status || '';
  let statusBg = s.status_bg || '#f59e0b';
  let statusFg = s.status_fg || '#000';

  if (s.is_running && isPhaseTimed && dur > 0) {
    displayClock = fmtClockLocal(liveRem);
    barRatio = Math.max(0, Math.min(1, liveRem / dur));
    if (liveRem < 0) {
      displayClockColor = '#ef4444';
      barColor = '#ef4444';
      borderColor = '#ef4444';
      statusText = 'OVERTIME';
      statusBg = '#ef4444';
      statusFg = '#fff';
    } else if (warnSec > 0 && liveRem <= warnSec) {
      displayClockColor = '#f59e0b';
      barColor = '#f59e0b';
      borderColor = '#f59e0b';
      statusText = 'WARNING';
      statusBg = '#f59e0b';
      statusFg = '#000';
    }
  }

  if (statusText) {
    $('status').style.display = 'inline-block';
    $('status').textContent = statusText;
    $('status').style.background = statusBg;
    $('status').style.color = statusFg;
  } else {
    $('status').style.display = 'none';
  }
  $('clock').textContent = displayClock;
  $('clock').style.color = displayClockColor;
  fitClock($('clock'), window);
  $('meta').textContent = s.meta || '';
  $('end').textContent = s.end_time || '';
  $('bar').style.width = Math.max(0, Math.min(100, barRatio * 100)) + '%';
  $('bar').style.background = barColor;
  if ($('halfTick')) $('halfTick').style.display = s.show_half ? 'block' : 'none';
  if ($('warnTick')) {
    const wr = (typeof s.warn_ratio === 'number') ? s.warn_ratio : 0;
    if (wr > 0 && wr < 1) {
      $('warnTick').style.left = (wr * 100) + '%';
      $('warnTick').style.display = 'block';
    } else {
      $('warnTick').style.display = 'none';
    }
  }
  const cleanSummary = (s.summary || '')
    .split('•')
    .map(p => p.replace(/\\s*\\(Press\\s+[^)]*\\)/gi, '').trim())
    .filter(p => p && !/^(press\\b|[nrmp]\\s+to\\b|space\\b|enter\\b)/i.test(p))
    .join('  •  ');
  $('summary').textContent = cleanSummary;
  document.body.style.borderColor = borderColor;
};
const speakerQuery = () => (viewMode === 'speaker' && selectedSpeaker > 0) ? `?speaker=${selectedSpeaker}` : '';
const statePollUrl = () => {
  const q = speakerQuery();
  const sep = q ? '&' : '?';
  return apiUrl(`/api/state${q}${sep}_t=${Date.now()}`);
};
async function pollOnce() {
  try {
    const r = await fetch(statePollUrl(), { cache: 'no-store' });
    if (r.ok) {
      applyState(await r.json(), true);
      lastEventAt = Date.now();
      if (!usingSse) setSyncDot('#f59e0b', 'Connected (live polling)');
    } else {
      setSyncDot('#ef4444', 'Disconnected — retrying...');
    }
  } catch (_) {
    setSyncDot('#ef4444', 'Disconnected — retrying...');
  }
}
function startPollingFallback() {
  if (pollTimer) return;
  usingSse = false;
  setSyncDot('#f59e0b', 'Connected (live polling)');
  pollOnce();
  pollTimer = setInterval(pollOnce, 1500);
}
function stopPollingFallback() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}
function connectStream() {
  if (sseSource) { try { sseSource.close(); } catch (_) {} sseSource = null; }
  if (!('EventSource' in window)) { startPollingFallback(); return; }
  try {
    sseSource = new EventSource(apiUrl(`/api/events${speakerQuery()}`));
    // Do NOT stop polling on onopen alone: proxies (Cloudflare/Pinggy) can return
    // HTTP 200 headers while buffering/stalling SSE payloads. Only trust onmessage.
    sseSource.onmessage = ev => {
      try {
        const data = JSON.parse(ev.data);
        if (data && data.type === 'keepalive') {
          lastEventAt = Date.now();
          return;
        }
        usingSse = true;
        lastEventAt = Date.now();
        stopPollingFallback();
        setSyncDot('#10b981', 'Live event stream connected');
        applyState(data, true);
      } catch (_) {}
    };
    sseSource.onerror = () => {
      startPollingFallback();
    };
  } catch (_) {
    startPollingFallback();
  }
}
// Watchdog: if no SSE message or keepalive arrives for >3.5s, fall back to polling
// automatically so remote tunnels NEVER freeze requiring a manual refresh.
setInterval(() => {
  if (Date.now() - lastEventAt > 3500) {
    startPollingFallback();
  }
}, 1500);
setInterval(() => { if (lastState && lastState.is_running) applyState(lastState, false); }, 100);
// Keep phone/tablet screen awake automatically while viewing the timer.
let _wakeLock = null;
async function ensureWakeLock() {
  if (!('wakeLock' in navigator) || document.hidden) return;
  if (_wakeLock && !_wakeLock.released) return;
  try {
    _wakeLock = await navigator.wakeLock.request('screen');
    _wakeLock.addEventListener('release', () => { _wakeLock = null; });
  } catch (_) {}
}
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) {
    ensureWakeLock();
    pollOnce();
    if (!usingSse || !sseSource || sseSource.readyState === 2) connectStream();
  }
});
document.addEventListener('click', ensureWakeLock, { passive: true });
document.addEventListener('touchstart', ensureWakeLock, { passive: true });
ensureWakeLock();
startPollingFallback();
connectStream();
$('speakersBtn').onclick = () => { lobbyOpen = !lobbyOpen; lastLobbySig = ''; $('lobby').classList.toggle('show', lobbyOpen); };
$('stageViewBtn').onclick = selectStage;
const sizeBtns = { corner: $('szCorner'), quarter: $('szQuarter'), half: $('szHalf'), full: $('szFull') };
const isPopupWindow = () => window.name === 'ConferenceTimerMirrorPopup' || Boolean(window.opener && !window.opener.closed);
const presetRect = mode => {
  const al = screen.availLeft || 0, at = screen.availTop || 0;
  const aw = screen.availWidth || screen.width || 1280;
  const ah = screen.availHeight || screen.height || 720;
  if (mode === 'corner') {
    const w = 380, h = 225;
    return { w, h, x: al + aw - w - 20, y: at + ah - h - 24 };
  }
  if (mode === 'quarter') {
    const w = Math.max(500, Math.floor(aw / 2) - 20);
    const h = Math.max(300, Math.floor(ah / 2) - 36);
    return { w, h, x: al + aw - w - 16, y: at + ah - h - 24 };
  }
  if (mode === 'half') {
    const w = Math.max(700, Math.floor(aw * 0.72));
    const h = Math.max(440, Math.floor(ah * 0.72));
    return { w, h, x: al + Math.floor((aw - w) / 2), y: at + Math.floor((ah - h) / 2) };
  }
  return { w: aw, h: ah, x: al, y: at };
};
const _fitCanvas = document.createElement('canvas');
const _fitCtx = _fitCanvas.getContext('2d');
const fitClock = (el, win) => {
  if (!el || !win || !_fitCtx) return;
  const cw = Math.max(el.clientWidth || 0, (win.innerWidth || 0) - 16);
  const ch = el.clientHeight || (win.innerHeight * 0.65);
  if (cw < 80 || ch < 36) return;
  const txt = (el.textContent || '00:00').trim();
  const tmpl = (txt.split(':').length === 3) ? '0:00:00' : (txt.startsWith('-') ? '-00:00' : '00:00');
  const cs = win.getComputedStyle(el);
  const fam = cs.fontFamily || 'Segoe UI, sans-serif';
  const weight = cs.fontWeight || '800';
  const availW = cw * 0.98;
  const availH = ch * 0.88;
  let lo = 16, hi = 720, best = 16;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    _fitCtx.font = `${weight} ${mid}px ${fam}`;
    const w = _fitCtx.measureText(tmpl).width;
    const h = mid * 0.78;
    if (w <= availW && h <= availH) { best = mid; lo = mid + 1; }
    else { hi = mid - 1; }
  }
  el.style.fontSize = best + 'px';
};
window.addEventListener('resize', () => fitClock($('clock'), window));
const applySizeClass = mode => {
  document.body.classList.remove('size-corner', 'size-quarter', 'size-half', 'mini');
  if (mode === 'corner' || mode === 'quarter' || mode === 'half') document.body.classList.add('size-' + mode);
  Object.entries(sizeBtns).forEach(([k, b]) => b && b.classList.toggle('active', k === mode));
  sessionStorage.setItem('ct_size', mode);
  requestAnimationFrame(() => fitClock($('clock'), window));
};
const isTouchMobile = () => window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches;
const toggleMobileFullscreen = () => {
  const el = document.documentElement;
  if (document.fullscreenElement) {
    document.exitFullscreen?.();
  } else if (el.requestFullscreen) {
    el.requestFullscreen().catch(() => {});
  } else if (el.webkitRequestFullscreen) {
    try { el.webkitRequestFullscreen(); } catch (_) {}
  }
};
const controlWindowSize = mode => {
  if (isTouchMobile()) {
    toggleMobileFullscreen();
    return;
  }
  const r = presetRect(mode);
  if (isPopupWindow()) {
    if (document.fullscreenElement) document.exitFullscreen?.();
    applySizeClass(mode);
    try { window.resizeTo(r.w, r.h); window.moveTo(r.x, r.y); } catch (_) {}
    return;
  }
  // Regular browser tab: open/focus a real popup window so the OS window itself resizes!
  const url = new URL(location.href);
  url.searchParams.set('mode', mode);
  const feat = `popup=yes,resizable=yes,scrollbars=no,width=${r.w},height=${r.h},left=${r.x},top=${r.y}`;
  const pop = window.open(url.toString(), 'ConferenceTimerMirrorPopup', feat);
  if (pop) {
    try { pop.focus(); } catch (_) {}
    // Keep the parent tab cleanly sized (never squash a full browser tab into a tiny corner)
    applySizeClass('full');
  } else {
    // Popup blocked fallback: apply CSS layout inside the current tab
    applySizeClass(mode);
  }
};
const initMode = new URLSearchParams(location.search).get('mode') || sessionStorage.getItem('ct_size') || 'full';
applySizeClass(isPopupWindow() ? initMode : 'full');
if (isPopupWindow() && initMode !== 'full') {
  const r = presetRect(initMode);
  try { window.resizeTo(r.w, r.h); window.moveTo(r.x, r.y); } catch (_) {}
}
sizeBtns.corner.onclick = () => controlWindowSize('corner');
sizeBtns.quarter.onclick = () => controlWindowSize('quarter');
sizeBtns.half.onclick = () => controlWindowSize('half');
sizeBtns.full.onclick = () => {
  if (isPopupWindow()) {
    applySizeClass('full');
    const r = presetRect('full');
    try { window.resizeTo(r.w, r.h); window.moveTo(r.x, r.y); } catch (_) {}
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  } else {
    applySizeClass('full');
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  }
};
if ('documentPictureInPicture' in window) {
  $('pipBtn').style.display = 'inline-block';
  $('pipBtn').onclick = async () => {
    try {
      const sz = sessionStorage.getItem('ct_size') || 'corner';
      const dims = sz === 'quarter' ? { width: 460, height: 220 } : sz === 'half' ? { width: 640, height: 320 } : { width: 310, height: 135 };
      const pip = await window.documentPictureInPicture.requestWindow(dims);
      pip.document.head.innerHTML = document.head.innerHTML;
      pip.document.body.className = 'mini';
      pip.document.body.innerHTML = '<div id="badges"><div id="phase"></div><div id="status"></div></div><div id="msg"></div><div id="clock">00:00</div><div class="bottom"><div class="track"><div id="bar"></div></div></div>';
      const sync = setInterval(() => {
        if (pip.closed) { clearInterval(sync); return; }
        for (const k of ['phase','status','msg','clock','bar']) {
          const src = $(k), dst = pip.document.getElementById(k);
          if (src && dst) { dst.textContent = src.textContent; dst.style.cssText = src.style.cssText; dst.className = src.className; }
        }
        fitClock(pip.document.getElementById('clock'), pip);
        pip.document.body.style.borderColor = document.body.style.borderColor;
      }, 250);
    } catch (_) {}
  };
}
</script>
</body>
</html>
"""

QUICK_MESSAGES: list[tuple[str, str]] = [
    ("Mic", "Please speak closer to the mic"),
    ("Wrap Up", "Please wrap up shortly"),
    ("Next Slide", "Please advance to the next slide"),
    ("Slower", "Please slow down slightly"),
    ("Q&A", "Time for Q&A"),
]


def get_monitors() -> list[tuple[int, int, int, int, bool]]:
    """Return list of (x, y, width, height, is_primary) for attached displays on Windows."""
    if not sys.platform.startswith("win"):
        return []
    monitors: list[tuple[int, int, int, int, bool]] = []
    try:
        user32 = ctypes.windll.user32

        class _MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        MONITORENUMPROC = ctypes.WINFUNCTYPE(
            wintypes.BOOL,
            wintypes.HMONITOR,
            wintypes.HDC,
            ctypes.POINTER(wintypes.RECT),
            wintypes.LPARAM,
        )

        def _callback(hmon: int, _hdc: int, _lprect: object, _lparam: int) -> bool:
            info = _MONITORINFO()
            info.cbSize = ctypes.sizeof(_MONITORINFO)
            if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                r = info.rcMonitor
                is_primary = bool(info.dwFlags & 1)
                monitors.append((r.left, r.top, r.right - r.left, r.bottom - r.top, is_primary))
            return True

        cb = MONITORENUMPROC(_callback)
        user32.EnumDisplayMonitors(None, None, cb, 0)
    except Exception:
        return []
    monitors.sort(key=lambda m: (not m[4], m[0], m[1]))
    return monitors

PRESETS: list[tuple[str, float, float]] = [
    ("3+1", 3, 1),
    ("5+2", 5, 2),
    ("10+5", 10, 5),
    ("15+5", 15, 5),
    ("20+10", 20, 10),
    ("30+10", 30, 10),
]

DEFAULT_CONFIG: dict[str, object] = {
    "talk_min": "15",
    "talk_warn_min": "2",
    "qa_min": "5",
    "qa_warn_min": "1",
    "buffer_min": "1",
    "auto_start_after_buffer": False,
    "sound_enabled": True,
    "always_on_top": False,
    "cf_tunnel_token": "",
    "cf_named_url": "",
}


# ---------------------------------------------------------------------------
# Pure Helpers (easily testable without GUI)
# ---------------------------------------------------------------------------
class Phase(Enum):
    READY = "READY"
    TALK = "TALK"
    QA = "Q&A"
    BUFFER = "BUFFER"
    DONE = "DONE"


@dataclass
class SpeakerItem:
    title: str
    talk_min: str = "15"
    talk_warn_min: str = "2"
    qa_min: str = "5"
    qa_warn_min: str = "1"
    buffer_min: str = "1"
    done: bool = False
    link: str = ""


@dataclass
class SessionRecord:
    finished_at: str
    title: str
    talk_planned: int
    talk_elapsed: int
    qa_planned: int
    qa_elapsed: int

    def summary_line(self) -> str:
        parts: list[str] = []
        if self.talk_planned > 0 or self.talk_elapsed > 0:
            parts.append(f"Talk {format_time(self.talk_elapsed)} / {format_time(self.talk_planned)}")
        if self.qa_planned > 0 or self.qa_elapsed > 0:
            parts.append(f"Q&A {format_time(self.qa_elapsed)} / {format_time(self.qa_planned)}")
        return "   |   ".join(parts) if parts else "No elapsed time recorded"


def is_valid_number_input(value: str) -> bool:
    """Allow empty string, partial decimal '.', integers, and non-negative floats."""
    if value == "" or value == ".":
        return True
    try:
        num = float(value)
    except ValueError:
        return False
    return num >= 0 and value.lower() not in {"inf", "-inf", "nan"} and "e" not in value.lower()


def parse_minutes_to_seconds(value: str) -> int:
    """Convert a minute string (supports decimals like '1.5') to whole seconds."""
    text = value.strip()
    if not text or text == ".":
        return 0
    try:
        minutes = float(text)
    except ValueError:
        return 0
    if minutes <= 0:
        return 0
    return int(round(minutes * 60))


def format_time(seconds: float) -> str:
    """Format seconds as MM:SS, HH:MM:SS (>= 1h), or -MM:SS for overtime."""
    negative = seconds < 0
    total = int(abs(seconds))
    if not negative and seconds > 0 and total == 0:
        total = 1 if seconds > 0.05 else 0
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    prefix = "-" if negative and total > 0 else ""
    if hours > 0:
        return f"{prefix}{hours:d}:{mins:02d}:{secs:02d}"
    return f"{prefix}{mins:02d}:{secs:02d}"


def format_min_chip(minutes: float) -> str:
    """Format a float minute value cleanly without trailing .0."""
    if minutes == int(minutes):
        return str(int(minutes))
    return f"{minutes:g}"


def compute_preset_warnings(talk_min: float, qa_min: float) -> tuple[str, str]:
    """Return sensible (talk_warn_min, qa_warn_min) strings for a preset."""
    if talk_min <= 5:
        talk_warn = 1.0
    elif talk_min <= 15:
        talk_warn = 2.0
    else:
        talk_warn = 5.0
    qa_warn = min(1.0, qa_min / 2.0) if qa_min > 0 else 0.0
    return format_min_chip(talk_warn), format_min_chip(qa_warn)


def compute_remaining_session_seconds(
    queue: list[SpeakerItem],
    current_index: int,
    phase: Phase,
    current_remaining: float,
    qa_duration: int,
    buffer_duration: int,
) -> int:
    """Compute total estimated seconds left for the whole remaining queue."""
    total = max(0.0, current_remaining)
    if phase == Phase.TALK:
        total += max(0, qa_duration)
        if current_index + 1 < len(queue):
            total += max(0, buffer_duration)
    elif phase == Phase.QA:
        if current_index + 1 < len(queue):
            total += max(0, buffer_duration)
    elif phase == Phase.READY:
        if 0 <= current_index < len(queue):
            total += max(0, qa_duration)
            if current_index + 1 < len(queue):
                total += max(0, buffer_duration)

    for idx in range(max(0, current_index + 1), len(queue)):
        it = queue[idx]
        if it.done:
            continue
        total += parse_minutes_to_seconds(it.talk_min)
        total += parse_minutes_to_seconds(it.qa_min)
        if idx + 1 < len(queue):
            total += parse_minutes_to_seconds(it.buffer_min)
    return int(round(total))


def _read_text_auto(path: Path) -> str:
    """Read UTF-8 (with/without BOM) or CP949 (Korean Excel CSV) safely."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp949", "utf-8"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_queue_file(
    path: Path,
    default_talk: str = "15",
    default_talk_warn: str = "2",
    default_qa: str = "5",
    default_qa_warn: str = "1",
    default_buffer: str = "1",
) -> list[SpeakerItem]:
    """Load speakers from a CSV or TXT file.

    CSV supports header columns (case-insensitive):
        title / speaker / name, talk_min / talk, talk_warn_min / talk_warn,
        qa_min / qa, qa_warn_min / qa_warn, buffer_min / buffer
    TXT supports one speaker per line:
        Name
        Name, talk_min, qa_min, buffer_min
    """
    content = _read_text_auto(path)
    items: list[SpeakerItem] = []

    def clean_num(val: str | None, fallback: str) -> str:
        s = (val or "").strip()
        return s if s and is_valid_number_input(s) and s != "." else fallback

    if path.suffix.lower() == ".csv":
        lines = [ln for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        if not lines:
            return []
        reader = list(csv.reader(lines))
        header = [h.strip().lower().replace(" ", "_") for h in reader[0]]
        known_headers = {
            "title", "speaker", "name", "talk", "talk_min", "talk_warn",
            "talk_warn_min", "qa", "qa_min", "q&a", "qa_warn", "qa_warn_min",
            "buffer", "buffer_min", "link", "url", "slides", "zoom",
        }
        has_header = any(h in known_headers for h in header)
        data_rows = reader[1:] if has_header else reader

        for row in data_rows:
            if not row or not any(c.strip() for c in row):
                continue
            if has_header:
                row_map = {header[i]: row[i].strip() for i in range(min(len(header), len(row)))}
                title = (
                    row_map.get("title")
                    or row_map.get("speaker")
                    or row_map.get("name")
                    or ""
                ).strip()
                talk_min = clean_num(row_map.get("talk_min") or row_map.get("talk"), default_talk)
                talk_warn = clean_num(row_map.get("talk_warn_min") or row_map.get("talk_warn"), default_talk_warn)
                qa_min = clean_num(row_map.get("qa_min") or row_map.get("qa") or row_map.get("q&a"), default_qa)
                qa_warn = clean_num(row_map.get("qa_warn_min") or row_map.get("qa_warn"), default_qa_warn)
                buffer_min = clean_num(row_map.get("buffer_min") or row_map.get("buffer"), default_buffer)
                link = (
                    row_map.get("link")
                    or row_map.get("url")
                    or row_map.get("slides")
                    or row_map.get("zoom")
                    or ""
                ).strip()
            else:
                title = row[0].strip()
                talk_min = clean_num(row[1] if len(row) > 1 else None, default_talk)
                qa_min = clean_num(row[2] if len(row) > 2 else None, default_qa)
                buffer_min = clean_num(row[3] if len(row) > 3 else None, default_buffer)
                link = row[4].strip() if len(row) > 4 else ""
                talk_warn = default_talk_warn
                qa_warn = default_qa_warn
            if not title:
                continue
            items.append(
                SpeakerItem(
                    title=title,
                    talk_min=talk_min,
                    talk_warn_min=talk_warn,
                    qa_min=qa_min,
                    qa_warn_min=qa_warn,
                    buffer_min=buffer_min,
                    link=link,
                )
            )
    else:
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            title = parts[0]
            if not title:
                continue
            talk_min = clean_num(parts[1] if len(parts) > 1 else None, default_talk)
            qa_min = clean_num(parts[2] if len(parts) > 2 else None, default_qa)
            buffer_min = clean_num(parts[3] if len(parts) > 3 else None, default_buffer)
            items.append(
                SpeakerItem(
                    title=title,
                    talk_min=talk_min,
                    talk_warn_min=default_talk_warn,
                    qa_min=qa_min,
                    qa_warn_min=default_qa_warn,
                    buffer_min=buffer_min,
                )
            )
    return items


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
class ConferenceTimerApp:
    """Modern dark-studio conference & presentation timer."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self._apply_window_icon()
        self.root.configure(bg=BG_MAIN)
        self.root.minsize(920, 580)
        self._center_window(1220, 760)

        # Load persisted config
        cfg = self._load_config()

        # Timer state (monotonic clock based)
        self.phase: Phase = Phase.READY
        self.running: bool = False
        self.paused: bool = False
        self.run_started_at: float | None = None
        self.phase_started_wall: datetime | None = None
        self.phase_accumulated: float = 0.0

        self.talk_duration: int = 0
        self.talk_warning: int = 0
        self.qa_duration: int = 0
        self.qa_warning: int = 0
        self.buffer_duration: int = 0

        self.talk_elapsed_final: int = 0
        self.qa_elapsed_final: int = 0

        self.sound_enabled: bool = bool(cfg.get("sound_enabled", True))
        self.always_on_top: bool = bool(cfg.get("always_on_top", False))
        self.auto_start_after_buffer: bool = bool(cfg.get("auto_start_after_buffer", False))
        self.fullscreen: bool = False
        self.chrome_hidden: bool = False

        # Per-phase alert tracking
        self._warn_alerted: bool = False
        self._overtime_alerted: bool = False
        self._blink_state: bool = False
        self._current_alert_level: str = "normal"  # ready|normal|warn|urgent|buffer|done

        # Scheduled after() handles
        self._timer_job: str | None = None
        self._blink_job: str | None = None
        self._notice_job: str | None = None

        # Speaker queue & session history
        self.queue: list[SpeakerItem] = self._load_queue()
        self.queue_index: int = -1
        self._queue_window: tk.Toplevel | None = None
        self._queue_tree: ttk.Treeview | None = None
        self._q_edit_vars: dict[str, tk.StringVar] = {}

        self.history: list[SessionRecord] = []
        self._log_window: tk.Toplevel | None = None
        self._log_listbox: tk.Listbox | None = None

        # Dual-monitor Stage Display (speaker-only view)
        self._stage_window: tk.Toplevel | None = None
        self._stage_fullscreen: bool = False
        self._stage_frame: tk.Frame | None = None
        self._stage_title_label: tk.Label | None = None
        self._stage_badge_col: tk.Frame | None = None
        self._stage_phase_badge: tk.Label | None = None
        self._stage_status_slot: tk.Frame | None = None
        self._stage_status_badge: tk.Label | None = None
        self._stage_msg_banner: tk.Label | None = None
        self._stage_timer_canvas: tk.Canvas | None = None
        self._stage_progress_canvas: tk.Canvas | None = None
        self._stage_meta_label: tk.Label | None = None
        self._stage_end_label: tk.Label | None = None
        self._stage_summary_label: tk.Label | None = None
        self._stage_font: tkfont.Font | None = None
        self._stage_last_fit_key: tuple[int, int, str] = (0, 0, "")
        self._stage_resize_job: str | None = None

        # Live Speaker Message state
        self.speaker_message: str = ""
        self.msg_var = tk.StringVar(value="")
        self.msg_flash_var = tk.BooleanVar(value=True)
        self.msg_auto_clear_var = tk.BooleanVar(value=True)
        self._msg_clear_job: str | None = None
        self._msg_blink_job: str | None = None
        self._msg_blink_state: bool = False
        self.msg_entry: tk.Entry | None = None
        self.main_msg_banner: tk.Label | None = None
        self.stage_btn: tk.Button | None = None

        # Settings dialog
        self._settings_window: tk.Toplevel | None = None
        self._settings_notebook: ttk.Notebook | None = None
        self._settings_sound_var = tk.BooleanVar(value=self.sound_enabled)
        self._settings_pin_var = tk.BooleanVar(value=self.always_on_top)
        self._settings_stage_btn: tk.Button | None = None
        self._settings_monitor_label: tk.Label | None = None

        # Zoom-style floating Mini Timer window
        self._mini_window: tk.Toplevel | None = None
        self._mini_frame: tk.Frame | None = None
        self._mini_phase_label: tk.Label | None = None
        self._mini_time_label: tk.Label | None = None
        self._mini_msg_label: tk.Label | None = None
        self._mini_progress_canvas: tk.Canvas | None = None
        self._mini_drag_offset: tuple[int, int] = (0, 0)
        self._mini_size_mode: str = "corner"
        self._mini_size_btns: dict[str, tk.Label] = {}
        self._mini_timer_var = tk.BooleanVar(value=False)
        self._settings_mini_btn: tk.Button | None = None

        # Local LAN Web Mirror server (OFF by default until enabled)
        self._web_server: ThreadingHTTPServer | None = None
        self._web_thread: threading.Thread | None = None
        self._web_lock = threading.Lock()
        self._web_cond = threading.Condition(self._web_lock)
        self._web_event_seq: int = 0
        self._web_last_sig: tuple[object, ...] | None = None
        self._web_state: dict[str, object] = {}
        self._web_clients: dict[int, float] = {}
        self._web_last_online_set: frozenset[int] = frozenset()
        self._web_presence_job: str | None = None
        self._web_mirror_var = tk.BooleanVar(value=False)
        self._web_url_label: tk.Label | None = None
        self._web_port: int = WEB_MIRROR_PORT
        self._web_last_ratio: float = 1.0
        self._web_last_bar_color: str = COLOR_READY
        self._web_last_warn_ratio: float = 0.0
        self._web_last_show_half: bool = False

        # Optional Cloudflare Quick Tunnel (public HTTPS link for remote speakers)
        self._cf_proc: subprocess.Popen[str] | None = None
        self._cf_url: str = ""
        self._cf_pending_url: str | None = None
        self._cf_verified_url: str | None = None
        self._cf_verifying: bool = False
        self._cf_ready: bool = False
        self._cf_failed: bool = False
        self._cf_failed_url: str | None = None
        self._cf_verify_gen: int = 0
        self._cf_poll_job: str | None = None
        self._cf_btn: tk.Button | None = None
        self._cf_copy_btn: tk.Button | None = None
        self._cf_status_label: tk.Label | None = None
        self._queue_cf_btn: tk.Button | None = None
        self._queue_cf_status_lbl: tk.Label | None = None

        # Optional Pinggy SSH Tunnel (zero-signup alternative to Cloudflare)
        self._pg_proc: subprocess.Popen[str] | None = None
        self._pg_url: str = ""
        self._pg_pending_url: str | None = None
        self._pg_poll_job: str | None = None
        self._pg_btn: tk.Button | None = None

        # Responsive sizing state
        self._last_size: tuple[int, int] = (0, 0)
        self._resize_job: str | None = None
        self._scale: float = 1.0
        self._progress_height: int = 34
        self._display_font_family: str = self._pick_display_font()
        self._timer_font = tkfont.Font(family=self._display_font_family, size=180, weight="bold")
        self._last_timer_fit_key: tuple[int, int, str] = (0, 0, "")
        self._timer_text_value: str = "00:00"
        self._timer_text_color: str = TEXT_PRIMARY
        self._top_field_labels: list[tk.Label] = []
        self._control_buttons: list[tk.Button] = []

        # Tk variables
        self.title_var = tk.StringVar(value="")
        self.talk_var = tk.StringVar(value=str(cfg.get("talk_min", "15")))
        self.talk_warn_var = tk.StringVar(value=str(cfg.get("talk_warn_min", "2")))
        self.qa_var = tk.StringVar(value=str(cfg.get("qa_min", "5")))
        self.qa_warn_var = tk.StringVar(value=str(cfg.get("qa_warn_min", "1")))
        self.buffer_var = tk.StringVar(value=str(cfg.get("buffer_min", "1")))
        self.auto_start_var = tk.BooleanVar(value=self.auto_start_after_buffer)
        self._cf_token_var = tk.StringVar(value=str(cfg.get("cf_tunnel_token", "")))
        self._cf_named_url_var = tk.StringVar(value=str(cfg.get("cf_named_url", "")))

        self._entry_widgets: list[tk.Entry] = []
        self._numeric_entries: list[tk.Entry] = []
        self._preset_buttons: list[tk.Button] = []

        self._build_ui()
        self._bind_events()

        if self.always_on_top:
            self.root.attributes("-topmost", True)
        self._update_toggle_buttons()
        self._update_queue_button()
        if self.queue:
            # Select first not-yet-done speaker automatically on startup
            first_pending = next((i for i, it in enumerate(self.queue) if not it.done), 0)
            self._load_speaker(first_pending, auto_start=False)
        else:
            self._update_ready_preview()
            self._refresh_display()
        # Start local LAN Web Mirror automatically so speakers can join right away
        self.start_web_mirror()

    def _pick_display_font(self) -> str:
        available = set(tkfont.families(self.root))
        for name in DISPLAY_FONT_CANDIDATES:
            if name in available:
                return name
        return UI_FONT

    # -----------------------------------------------------------------------
    # Window / Config Helpers
    # -----------------------------------------------------------------------
    def _center_window(self, width: int, height: int) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - width) // 2)
        y = max(0, (sh - height) // 2 - 20)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _load_config(self) -> dict[str, object]:
        try:
            if CONFIG_PATH.exists():
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    merged = dict(DEFAULT_CONFIG)
                    merged.update(data)
                    return merged
        except OSError:
            pass
        except json.JSONDecodeError:
            pass
        return dict(DEFAULT_CONFIG)

    def _save_config(self) -> None:
        data = {
            "talk_min": self.talk_var.get().strip() or "0",
            "talk_warn_min": self.talk_warn_var.get().strip() or "0",
            "qa_min": self.qa_var.get().strip() or "0",
            "qa_warn_min": self.qa_warn_var.get().strip() or "0",
            "buffer_min": self.buffer_var.get().strip() or "0",
            "auto_start_after_buffer": bool(self.auto_start_var.get()),
            "sound_enabled": self.sound_enabled,
            "always_on_top": self.always_on_top,
            "cf_tunnel_token": self._cf_token_var.get().strip(),
            "cf_named_url": self._cf_named_url_var.get().strip().rstrip("/"),
        }
        try:
            CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _load_queue(self) -> list[SpeakerItem]:
        try:
            if QUEUE_PATH.exists():
                raw = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    items: list[SpeakerItem] = []
                    for entry in raw:
                        if not isinstance(entry, dict):
                            continue
                        title = str(entry.get("title", "")).strip()
                        if not title:
                            continue
                        items.append(
                            SpeakerItem(
                                title=title,
                                talk_min=str(entry.get("talk_min", "15")),
                                talk_warn_min=str(entry.get("talk_warn_min", "2")),
                                qa_min=str(entry.get("qa_min", "5")),
                                qa_warn_min=str(entry.get("qa_warn_min", "1")),
                                buffer_min=str(entry.get("buffer_min", "1")),
                                done=bool(entry.get("done", False)),
                                link=str(entry.get("link", "")).strip(),
                            )
                        )
                    return items
        except (OSError, json.JSONDecodeError):
            pass
        return []

    def _save_queue(self) -> None:
        payload = [
            {
                "title": it.title,
                "talk_min": it.talk_min,
                "talk_warn_min": it.talk_warn_min,
                "qa_min": it.qa_min,
                "qa_warn_min": it.qa_warn_min,
                "buffer_min": it.buffer_min,
                "done": it.done,
                "link": it.link,
            }
            for it in self.queue
        ]
        try:
            QUEUE_PATH.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    # -----------------------------------------------------------------------
    # UI Construction
    # -----------------------------------------------------------------------
    def _build_ui(self) -> None:
        self._build_menu_bar()
        self._build_top_bar()
        self._build_center_stage()
        self._build_bottom_bar()

    def _build_menu_bar(self) -> None:
        """Standard desktop menu bar directly under the title bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # Session menu
        session_menu = tk.Menu(menubar, tearoff=0)
        session_menu.add_command(label="Speaker Queue...\tQ", command=self.open_queue_window)
        session_menu.add_command(label="Session Log...\tL", command=self.open_log_window)
        session_menu.add_command(label="Stage Display\tD", command=self.toggle_stage_display)
        session_menu.add_command(label="Reset Timer\tR", command=self.reset)
        session_menu.add_separator()
        session_menu.add_command(label="Exit", command=self._on_close)
        menubar.add_cascade(label="File", menu=session_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Clean Mode (Hide UI)\tH", command=self.toggle_chrome_visibility)
        view_menu.add_command(label="Fullscreen\tF", command=self.toggle_fullscreen)
        view_menu.add_separator()
        view_menu.add_checkbutton(
            label="Mini Timer (Floating)\tI",
            variable=self._mini_timer_var,
            command=self.toggle_mini_timer,
        )
        view_menu.add_checkbutton(
            label="Web Mirror Server",
            variable=self._web_mirror_var,
            command=self.toggle_web_mirror,
        )
        view_menu.add_separator()
        view_menu.add_checkbutton(
            label="Always on Top (Pin)\tT",
            variable=self._settings_pin_var,
            command=self._toggle_pin_from_settings,
        )
        menubar.add_cascade(label="View", menu=view_menu)

        # Settings menu
        settings_menu = tk.Menu(menubar, tearoff=0)
        settings_menu.add_command(
            label="Preferences...\tCtrl+,",
            command=lambda: self.open_settings_window(initial_tab=0),
        )
        settings_menu.add_separator()
        settings_menu.add_checkbutton(
            label="Sound Alerts\tM",
            variable=self._settings_sound_var,
            command=self._toggle_sound_from_settings,
        )
        settings_menu.add_command(label="Sound Test", command=self.test_sound)
        menubar.add_cascade(label="Settings", menu=settings_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(
            label="Guide & Shortcuts",
            command=lambda: self.open_settings_window(initial_tab=1),
        )
        help_menu.add_separator()
        help_menu.add_command(
            label=f"About {APP_TITLE}",
            command=lambda: self.open_settings_window(initial_tab=2),
        )
        menubar.add_cascade(label="Help", menu=help_menu)

    def _build_top_bar(self) -> None:
        self.top_bar = tk.Frame(self.root, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        self.top_bar.pack(fill="x", padx=12, pady=(8, 0))

        inner = tk.Frame(self.top_bar, bg=BG_CARD)
        inner.pack(fill="x", padx=12, pady=6)

        # Left side: Speaker / Session title (+ subtle Open Link button when speaker has a URL)
        title_box = tk.Frame(inner, bg=BG_CARD)
        title_box.pack(side="left", padx=(0, 14))
        title_hdr = tk.Frame(title_box, bg=BG_CARD)
        title_hdr.pack(fill="x")
        lbl = tk.Label(
            title_hdr,
            text="SESSION / SPEAKER",
            font=(UI_FONT, 10, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        )
        lbl.pack(side="left")
        self._top_field_labels.append(lbl)
        self.speaker_link_btn = tk.Button(
            title_hdr,
            text="Open Link ↗",
            command=self._open_active_speaker_link,
            font=(UI_FONT, 8, "bold"),
            bg=BG_CARD,
            fg=COLOR_READY,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=4,
            pady=0,
            cursor="hand2",
        )
        self.title_entry = tk.Entry(
            title_box,
            textvariable=self.title_var,
            width=20,
            font=(UI_FONT, 12),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            highlightcolor=COLOR_ACCENT,
            disabledbackground="#161E2E",
            disabledforeground=TEXT_MUTED,
        )
        self.title_entry.pack(ipady=4, pady=(2, 0))
        self._entry_widgets.append(self.title_entry)

        # Middle: Duration inputs (Talk group | separator | Q&A group)
        vcmd = (self.root.register(is_valid_number_input), "%P")
        inputs_row = tk.Frame(inner, bg=BG_CARD)
        inputs_row.pack(side="left", padx=(0, 14))

        talk_fields = [
            ("TALK (MIN)", self.talk_var, 6),
            ("TALK WARN", self.talk_warn_var, 5),
        ]
        qa_fields = [
            ("Q&A (MIN)", self.qa_var, 6),
            ("Q&A WARN", self.qa_warn_var, 5),
        ]

        def add_group(specs: list[tuple[str, tk.StringVar, int]]) -> None:
            for label_text, var, width in specs:
                box = tk.Frame(inputs_row, bg=BG_CARD)
                box.pack(side="left", padx=(0, 8))
                flbl = tk.Label(
                    box,
                    text=label_text,
                    font=(UI_FONT, 10, "bold"),
                    fg=TEXT_MUTED,
                    bg=BG_CARD,
                )
                flbl.pack(anchor="w")
                self._top_field_labels.append(flbl)
                entry = tk.Entry(
                    box,
                    textvariable=var,
                    width=width,
                    justify="center",
                    validate="key",
                    validatecommand=vcmd,
                    font=(UI_FONT, 12, "bold"),
                    bg=BG_INPUT,
                    fg=TEXT_PRIMARY,
                    insertbackground=TEXT_PRIMARY,
                    relief="flat",
                    highlightbackground=BORDER,
                    highlightthickness=1,
                    highlightcolor=COLOR_ACCENT,
                    disabledbackground="#161E2E",
                    disabledforeground=TEXT_MUTED,
                )
                entry.pack(ipady=4, pady=(2, 0))
                self._entry_widgets.append(entry)
                self._numeric_entries.append(entry)
                var.trace_add("write", lambda *_: self._on_duration_edited())

        add_group(talk_fields)
        # Visual divider separating Talk and Q&A settings
        divider = tk.Frame(inputs_row, bg=BORDER, width=1, height=40)
        divider.pack(side="left", padx=(10, 18), pady=(6, 0))
        add_group(qa_fields)

        # Right side: Quick presets (Settings lives in the top native menu bar)
        preset_box = tk.Frame(inner, bg=BG_CARD)
        preset_box.pack(side="right")
        plbl = tk.Label(
            preset_box,
            text="PRESETS (TALK + Q&A)",
            font=(UI_FONT, 10, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        )
        plbl.pack(anchor="w")
        self._top_field_labels.append(plbl)
        chips_row = tk.Frame(preset_box, bg=BG_CARD)
        chips_row.pack(pady=(2, 0))
        for label, t_min, q_min in PRESETS:
            btn = tk.Button(
                chips_row,
                text=label,
                font=(UI_FONT, 10, "bold"),
                bg=BG_INPUT,
                fg=TEXT_SECONDARY,
                activebackground=COLOR_ACCENT,
                activeforeground=TEXT_PRIMARY,
                disabledforeground="#475569",
                relief="flat",
                bd=0,
                padx=10,
                pady=5,
                cursor="hand2",
                command=lambda tm=t_min, qm=q_min: self.apply_preset(tm, qm),
            )
            btn.pack(side="left", padx=(0, 4))
            self._attach_hover(btn, BG_INPUT, "#334155")
            self._preset_buttons.append(btn)

    def _build_center_stage(self) -> None:
        self.stage = tk.Frame(
            self.root,
            bg=BG_MAIN,
            highlightbackground=BG_MAIN,
            highlightthickness=3,
        )
        self.stage.pack(fill="both", expand=True, padx=12, pady=6)

        center = tk.Frame(self.stage, bg=BG_MAIN)
        center.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.98, relheight=0.99)

        # Subtle floating button shown ONLY when top/bottom chrome is hidden (Clean Mode)
        self.show_ui_btn = tk.Button(
            self.stage,
            text="Show UI (H)",
            command=self.toggle_chrome_visibility,
            font=(UI_FONT, 10, "bold"),
            bg="#1A1A1A",
            fg="#A3A3A3",
            activebackground="#333333",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(self.show_ui_btn, "#1A1A1A", "#333333")

        # Optional live title banner (only packed when a title is entered so height isn't wasted)
        self.banner_title_label = tk.Label(
            center,
            text="",
            font=(UI_FONT, 18, "bold"),
            fg=TEXT_SECONDARY,
            bg=BG_MAIN,
        )

        # Phase + status badge stacked vertically (WARNING/OVERTIME/PAUSED at 6 o'clock)
        self.badge_col = tk.Frame(center, bg=BG_MAIN)
        self.badge_col.pack(fill="x", pady=(4, 0))

        self.phase_badge = tk.Label(
            self.badge_col,
            text="READY",
            font=(UI_FONT, 20, "bold"),
            fg=BG_MAIN,
            bg=COLOR_READY,
            padx=26,
            pady=3,
        )
        self.phase_badge.pack(side="top")

        # Full-width reserved slot at 6 o'clock so WARNING/OVERTIME/PAUSED is NEVER squished
        self.status_slot = tk.Frame(self.badge_col, bg=BG_MAIN, height=40)
        self.status_slot.pack(side="top", fill="x", pady=(6, 0))
        self.status_slot.pack_propagate(False)

        self.status_badge = tk.Label(
            self.status_slot,
            text="",
            font=(UI_FONT, 13, "bold"),
            fg=BG_MAIN,
            bg=COLOR_WARN,
            padx=18,
            pady=3,
        )
        # Shown dynamically inside status_slot when PAUSED, WARNING, or OVERTIME

        # Bottom block anchored cleanly so timer gets maximum vertical room
        bottom_block = tk.Frame(center, bg=BG_MAIN)
        bottom_block.pack(side="bottom", fill="x", pady=(0, 4))

        # Meta info row above progress bar (start time, elapsed / wall-clock end estimate)
        meta_row = tk.Frame(bottom_block, bg=BG_MAIN)
        meta_row.pack(fill="x", padx=16, pady=(0, 4))

        self.elapsed_meta_label = tk.Label(
            meta_row,
            text="Elapsed 00:00",
            font=(UI_FONT, 13),
            fg=TEXT_SECONDARY,
            bg=BG_MAIN,
        )
        self.elapsed_meta_label.pack(side="left")

        self.end_time_label = tk.Label(
            meta_row,
            text="",
            font=(UI_FONT, 13),
            fg=TEXT_SECONDARY,
            bg=BG_MAIN,
        )
        self.end_time_label.pack(side="right")

        # Custom Canvas progress bar (immune to OS ttk theme bugs)
        self.progress_canvas = tk.Canvas(
            bottom_block,
            height=self._progress_height,
            bg=BG_MAIN,
            highlightthickness=0,
            bd=0,
        )
        self.progress_canvas.pack(fill="x", padx=16, pady=(0, 4))
        self.progress_canvas.bind("<Configure>", lambda _e: self._draw_progress_bar())

        # Persistent session summary / transient notice
        self.summary_label = tk.Label(
            bottom_block,
            text="Press Enter to begin",
            font=(UI_FONT, 14),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        )
        self.summary_label.pack(pady=(0, 0))

        # High-contrast speaker message banner (shown only when a message is active)
        self.main_msg_banner = tk.Label(
            center,
            text="",
            font=(UI_FONT, 18, "bold"),
            fg=BG_MAIN,
            bg=COLOR_MSG_BG,
            padx=24,
            pady=6,
            wraplength=1000,
        )

        # Main giant countdown clock on Canvas (measures real pixel bbox, NEVER clips!)
        self.timer_canvas = tk.Canvas(
            center,
            bg=BG_MAIN,
            highlightthickness=0,
            bd=0,
        )
        self.timer_canvas.pack(expand=True, fill="both")
        self.timer_canvas.bind("<Configure>", lambda _e: self._schedule_resize_update())

    def _build_bottom_bar(self) -> None:
        self.bottom_bar = tk.Frame(self.root, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        self.bottom_bar.pack(fill="x", padx=12, pady=(0, 8))

        # Slim Speaker Message & Dual-Monitor Stage Display bar
        msg_row = tk.Frame(self.bottom_bar, bg=BG_CARD)
        msg_row.pack(fill="x", padx=12, pady=(6, 3))

        tk.Label(
            msg_row,
            text="MSG (S):",
            font=(UI_FONT, 9, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(side="left", padx=(0, 4))

        self.msg_entry = tk.Entry(
            msg_row,
            textvariable=self.msg_var,
            font=(UI_FONT, 10),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            width=20,
        )
        self.msg_entry.pack(side="left", ipady=2, padx=(0, 4))

        self.msg_send_btn = self._make_button(
            msg_row, "Send", self.send_speaker_message, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER
        )
        self.msg_send_btn.configure(font=(UI_FONT, 9, "bold"), padx=8, pady=2)
        self.msg_send_btn.pack(side="left", padx=(0, 3))

        self.msg_clear_btn = self._make_button(
            msg_row, "Clear", self.clear_speaker_message, BG_INPUT, "#334155"
        )
        self.msg_clear_btn.configure(font=(UI_FONT, 9, "bold"), padx=7, pady=2)
        self.msg_clear_btn.pack(side="left", padx=(0, 6))

        for label, full_text in QUICK_MESSAGES:
            qb = tk.Button(
                msg_row,
                text=label,
                command=lambda m=full_text: self.send_speaker_message(m),
                font=(UI_FONT, 9),
                bg=BG_INPUT,
                fg=TEXT_SECONDARY,
                activebackground="#334155",
                activeforeground=TEXT_PRIMARY,
                relief="flat",
                bd=0,
                padx=7,
                pady=2,
                cursor="hand2",
            )
            qb.pack(side="left", padx=(0, 3))
            self._attach_hover(qb, BG_INPUT, "#334155")

        # Minimal 2-button phone-view controls flush right above Stage/Hide/Full.
        # Local -> same Wi-Fi QR + Copy; Online -> dropdown when off, QR + Copy + Stop when on.
        self.mirror_link_bar = tk.Frame(msg_row, bg=BG_CARD)
        self.mirror_qr_btn = tk.Button(
            self.mirror_link_bar,
            text="Local",
            command=lambda: self.open_qr_popup("local"),
            font=(UI_FONT, 8, "bold"),
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self._attach_hover(self.mirror_qr_btn, BG_INPUT, "#334155")
        self.mirror_qr_btn.pack(side="left", padx=(0, 5))
        self.mirror_cf_btn = tk.Button(
            self.mirror_link_bar,
            text="Online ▾",
            command=self._on_online_btn_click,
            font=(UI_FONT, 8, "bold"),
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self._attach_hover(self.mirror_cf_btn, BG_INPUT, "#334155")
        self.mirror_cf_btn.pack(side="left")

        # Flash / 15s auto-clear live inside Settings → Queue & Speaker Messages
        # to keep the bottom message row clean and prevent right-edge clipping.

        btn_row = tk.Frame(self.bottom_bar, bg=BG_CARD)
        btn_row.pack(fill="x", padx=12, pady=(2, 2))

        left_group = tk.Frame(btn_row, bg=BG_CARD)
        left_group.pack(side="left")

        self.start_btn = self._make_button(
            left_group, "Start (Enter)", self.toggle_start_pause, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER
        )
        self.start_btn.pack(side="left", padx=(0, 5))

        self.next_btn = self._make_button(
            left_group, "Next (N)", self.next_phase, COLOR_BTN, COLOR_BTN_HOVER
        )
        self.next_btn.pack(side="left", padx=(0, 8))

        self.minus_btn = self._make_button(
            left_group, "-30s (-)", lambda: self.adjust_current_duration(-30), BG_INPUT, "#334155"
        )
        self.minus_btn.pack(side="left", padx=(0, 4))

        self.plus_btn = self._make_button(
            left_group, "+30s (=)", lambda: self.adjust_current_duration(30), BG_INPUT, "#334155"
        )
        self.plus_btn.pack(side="left", padx=(0, 14))

        self.reset_btn = self._make_button(
            left_group, "Reset (R)", self.reset, COLOR_BTN_DANGER, COLOR_BTN_DANGER_HOVER
        )
        self.reset_btn.pack(side="left")

        right_group = tk.Frame(btn_row, bg=BG_CARD)
        right_group.pack(side="right")

        self.sound_btn = self._make_button(
            right_group, "Sound (M)", self.toggle_sound, BG_INPUT, "#334155"
        )
        self.sound_btn.pack(side="left", padx=(0, 5))

        self.top_btn = self._make_button(
            right_group, "Pin (T)", self.toggle_always_on_top, BG_INPUT, "#334155"
        )
        self.top_btn.pack(side="left", padx=(0, 5))

        self.queue_btn = self._make_button(
            right_group, "Queue (Q)", self.open_queue_window, BG_INPUT, "#334155"
        )
        self.queue_btn.pack(side="left", padx=(0, 5))

        self.log_btn = self._make_button(
            right_group, "Log (L)", self.open_log_window, BG_INPUT, "#334155"
        )
        self.log_btn.pack(side="left", padx=(0, 5))

        self.stage_btn = self._make_button(
            right_group, "Stage (D)", self.toggle_stage_display, BG_INPUT, "#334155"
        )
        self.stage_btn.pack(side="left", padx=(0, 5))

        self.hide_ui_btn = self._make_button(
            right_group, "Hide (H)", self.toggle_chrome_visibility, BG_INPUT, "#334155"
        )
        self.hide_ui_btn.pack(side="left", padx=(0, 5))

        self.full_btn = self._make_button(
            right_group, "Full (F)", self.toggle_fullscreen, COLOR_BTN, COLOR_BTN_HOVER
        )
        self.full_btn.pack(side="left")

        self.hint_label = tk.Label(
            self.bottom_bar,
            text="Enter: Start/Pause  •  N: Next  •  All shortcuts: Settings (Ctrl+,)",
            font=(UI_FONT, 10),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
        )
        self.hint_label.pack(padx=10, pady=(2, 8))

    def _apply_window_icon(self) -> None:
        if not sys.platform.startswith("win"):
            return
        base_dirs = [Path(getattr(sys, "_MEIPASS", APP_DIR)), APP_DIR / "docs", APP_DIR]
        for d in base_dirs:
            ico = d / "twominleft.ico"
            if ico.exists():
                try:
                    self.root.iconbitmap(str(ico))
                    return
                except tk.TclError:
                    pass

    def _make_button(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        bg: str,
        hover_bg: str,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=(UI_FONT, 10, "bold"),
            bg=bg,
            fg=TEXT_PRIMARY,
            activebackground=hover_bg,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
            highlightbackground=bg,
        )
        self._attach_hover(btn, bg, hover_bg)
        if btn.winfo_toplevel() is self.root:
            self._control_buttons.append(btn)
        return btn

    def _attach_hover(self, widget: tk.Button, normal_bg: str, hover_bg: str) -> None:
        widget._normal_bg = normal_bg  # type: ignore[attr-defined]
        widget._hover_bg = hover_bg    # type: ignore[attr-defined]

        def on_enter(_e: tk.Event) -> None:
            if str(widget["state"]) != "disabled":
                widget.configure(bg=getattr(widget, "_hover_bg", hover_bg))

        def on_leave(_e: tk.Event) -> None:
            if str(widget["state"]) != "disabled":
                widget.configure(bg=getattr(widget, "_normal_bg", normal_bg))

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    # -----------------------------------------------------------------------
    # Event Bindings
    # -----------------------------------------------------------------------
    def _bind_events(self) -> None:
        self.root.bind("<Configure>", self._on_resize)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Primary Start/Pause: Enter works everywhere (including Title and duration inputs)
        self.root.bind_all("<Return>", self._enter_guard)
        self.root.bind_all("<KP_Enter>", self._enter_guard)
        # Secondary Start/Pause: Space works outside text inputs (never blocks Title spaces)
        self.root.bind_all("<space>", self._space_guard)

        for key in ("<Key-n>", "<Key-N>"):
            self.root.bind_all(key, self._shortcut_guard(self.next_phase))
        for key in ("<Key-r>", "<Key-R>"):
            self.root.bind_all(key, self._shortcut_guard(self.reset))
        for key in ("<Key-f>", "<Key-F>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_fullscreen))
        self.root.bind_all("<F11>", lambda _e: self.toggle_fullscreen())
        self.root.bind_all("<Escape>", self._escape_guard)

        for key in ("<Key-m>", "<Key-M>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_sound))
        for key in ("<Key-t>", "<Key-T>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_always_on_top))
        for key in ("<Key-l>", "<Key-L>"):
            self.root.bind_all(key, self._shortcut_guard(self.open_log_window))
        for key in ("<Key-q>", "<Key-Q>"):
            self.root.bind_all(key, self._shortcut_guard(self.open_queue_window))
        for key in ("<Key-h>", "<Key-H>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_chrome_visibility))
        for key in ("<Key-p>", "<Key-P>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_pause_only))
        for key in ("<Key-d>", "<Key-D>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_stage_display))
        for key in ("<Key-s>", "<Key-S>"):
            self.root.bind_all(key, self._shortcut_guard(self.focus_message_entry))
        for key in ("<Key-i>", "<Key-I>"):
            self.root.bind_all(key, self._shortcut_guard(self.toggle_mini_timer))
        self.root.bind_all("<Control-comma>", lambda _e: self.open_settings_window())
        if sys.platform == "darwin":
            self.root.bind_all("<Command-comma>", lambda _e: self.open_settings_window())
        # Double-clicking stage toggles Clean Presentation Mode quickly
        self.timer_canvas.bind("<Double-Button-1>", lambda _e: self.toggle_chrome_visibility())
        # When paused, any regular key (except direct action shortcuts) resumes immediately
        self.root.bind_all("<KeyPress>", self._any_key_resume_guard, add="+")
        self.root.bind_all("<KeyPress>", self._ime_shortcut_fallback, add="+")

        for key in ("<plus>", "<equal>", "<KP_Add>"):
            self.root.bind_all(key, self._shortcut_guard(lambda: self.adjust_current_duration(30)))
        for key in ("<minus>", "<KP_Subtract>"):
            self.root.bind_all(key, self._shortcut_guard(lambda: self.adjust_current_duration(-30)))

        # Note: Enter is handled globally by _enter_guard to start/pause from any Entry
        self.title_var.trace_add("write", lambda *_: self._refresh_title_banner())

    def _is_dialog_event(self, event: tk.Event) -> bool:
        top = event.widget.winfo_toplevel()
        if self._log_window is not None and self._log_window.winfo_exists() and top == self._log_window:
            return True
        if self._queue_window is not None and self._queue_window.winfo_exists() and top == self._queue_window:
            return True
        if self._stage_window is not None and self._stage_window.winfo_exists() and top == self._stage_window:
            return True
        if self._settings_window is not None and self._settings_window.winfo_exists() and top == self._settings_window:
            return True
        return False

    def _escape_guard(self, event: tk.Event) -> str | None:
        top = event.widget.winfo_toplevel()
        if self._queue_window is not None and self._queue_window.winfo_exists() and top == self._queue_window:
            self._queue_window.destroy()
            return "break"
        if self._log_window is not None and self._log_window.winfo_exists() and top == self._log_window:
            self._log_window.destroy()
            return "break"
        if self._settings_window is not None and self._settings_window.winfo_exists() and top == self._settings_window:
            self._settings_window.destroy()
            return "break"
        self.exit_fullscreen()
        return None

    def _enter_guard(self, event: tk.Event) -> str | None:
        if self._is_dialog_event(event):
            return None
        # Inside the speaker message Entry, Enter sends the message instead of pausing
        if self.msg_entry is not None and event.widget == self.msg_entry:
            self.send_speaker_message()
            self.root.focus_set()
            return "break"
        self.toggle_start_pause()
        return "break"

    def _space_guard(self, event: tk.Event) -> str | None:
        focused = self.root.focus_get()
        if self._is_dialog_event(event):
            return None
        # Never steal Space when typing inside any Entry (especially Session/Speaker Title)
        if isinstance(focused, tk.Entry):
            return None
        self.toggle_start_pause()
        return "break"

    def _any_key_resume_guard(self, event: tk.Event) -> str | None:
        if not self.paused or self.phase not in (Phase.TALK, Phase.QA, Phase.BUFFER):
            return None
        if self._is_dialog_event(event):
            return None
        if isinstance(self.root.focus_get(), tk.Entry):
            return None
        # Ignore modifier keys and keys that already perform a dedicated action
        ignored = {
            "Shift_L", "Shift_R", "Control_L", "Control_R",
            "Alt_L", "Alt_R", "Meta_L", "Meta_R",
            "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "Scroll_Lock",
            "Escape", "F11",
            "r", "R", "n", "N", "f", "F", "m", "M", "t", "T",
            "h", "H", "q", "Q", "l", "L", "d", "D", "s", "S", "i", "I",
            "Return", "KP_Enter", "space", "p", "P",
            "plus", "equal", "KP_Add", "minus", "KP_Subtract",
        }
        if event.keysym in ignored:
            return None
        self.toggle_start_pause()
        return "break"

    def _ime_shortcut_fallback(self, event: tk.Event) -> str | None:
        """Handle Windows Korean/CJK IME where keysym arrives as '??' instead of ASCII."""
        if event.keysym != "??":
            return None
        if isinstance(self.root.focus_get(), tk.Entry) or self._is_dialog_event(event):
            return None
        vk_map: dict[int, Callable[[], None]] = {
            82: self.reset,                    # R
            78: self.next_phase,               # N
            80: self.toggle_pause_only,        # P
            77: self.toggle_sound,             # M
            84: self.toggle_always_on_top,     # T
            72: self.toggle_chrome_visibility, # H
            81: self.open_queue_window,        # Q
            76: self.open_log_window,          # L
            68: self.toggle_stage_display,     # D
            83: self.focus_message_entry,      # S
            73: self.toggle_mini_timer,        # I
            70: self.toggle_fullscreen,        # F
        }
        action = vk_map.get(event.keycode)
        if action is None:
            return None
        action()
        return "break"

    def _shortcut_guard(self, callback: Callable[[], None]) -> Callable[[tk.Event], str | None]:
        def handler(event: tk.Event) -> str | None:
            focused = self.root.focus_get()
            if isinstance(focused, tk.Entry):
                return None
            if self._is_dialog_event(event):
                return None
            callback()
            return "break"

        return handler

    # -----------------------------------------------------------------------
    # Responsive Scaling (debounced so maximize/fullscreen gets true geometry)
    # -----------------------------------------------------------------------
    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        if (event.width, event.height) == self._last_size or event.width < 200 or event.height < 200:
            return
        self._last_size = (event.width, event.height)
        self._schedule_resize_update()

    def _schedule_resize_update(self) -> None:
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(30, self._apply_responsive_layout)

    def _apply_responsive_layout(self) -> None:
        self._resize_job = None
        w = max(self.root.winfo_width(), 200)
        h = max(self.root.winfo_height(), 200)

        # Single balanced scale factor for chrome & supporting text
        scale_h = h / 760.0
        scale_w = w / 1220.0
        self._scale = max(0.75, min(2.0, min(scale_h, scale_w)))

        top_lbl_size = max(9, min(14, int(10 * self._scale)))
        entry_size = max(11, min(18, int(12 * self._scale)))
        preset_size = max(9, min(15, int(10.5 * self._scale)))
        btn_size = max(10, min(14, int(10.5 * self._scale)))
        btn_px = max(7, min(13, int(9 * self._scale)))
        btn_py = max(5, min(10, int(6 * self._scale)))

        for lbl in self._top_field_labels:
            lbl.configure(font=(UI_FONT, top_lbl_size, "bold"))
        for entry in self._entry_widgets:
            weight = "normal" if entry is self.title_entry else "bold"
            entry.configure(font=(UI_FONT, entry_size, weight))
        for btn in self._preset_buttons:
            btn.configure(font=(UI_FONT, preset_size, "bold"), padx=max(7, int(9 * self._scale)), pady=max(4, int(5 * self._scale)))
        self._control_buttons = [b for b in self._control_buttons if b.winfo_exists()]
        for btn in self._control_buttons:
            btn.configure(font=(UI_FONT, btn_size, "bold"), padx=btn_px, pady=btn_py)

        badge_size = max(14, min(42, int(22 * self._scale)))
        status_size = max(11, min(26, int(14 * self._scale)))
        banner_size = max(13, min(36, int(20 * self._scale)))
        summary_size = max(12, min(26, int(15 * self._scale)))
        meta_size = max(12, min(24, int(13.5 * self._scale)))
        hint_size = max(9, min(14, int(10 * self._scale)))
        self._progress_height = max(24, min(50, int(34 * self._scale)))

        self.phase_badge.configure(font=(UI_FONT, badge_size, "bold"))
        self.status_badge.configure(font=(UI_FONT, status_size, "bold"))
        self.status_slot.configure(height=max(38, int(status_size * 2.5)))
        self.banner_title_label.configure(font=(UI_FONT, banner_size, "bold"))
        self.summary_label.configure(font=(UI_FONT, summary_size))
        self.elapsed_meta_label.configure(font=(UI_FONT, meta_size))
        self.end_time_label.configure(font=(UI_FONT, meta_size))
        self.hint_label.configure(font=(UI_FONT, hint_size))
        self.progress_canvas.configure(height=self._progress_height)

        self.root.update_idletasks()
        self._render_timer_text(force=True)
        self._draw_progress_bar()

    def _render_clock_on_canvas(
        self,
        canvas: tk.Canvas,
        font_obj: tkfont.Font,
        last_fit_key: tuple[int, int, str],
        value: str,
        color: str,
        force: bool = False,
    ) -> tuple[int, int, str]:
        """Render fixed-slot countdown clock on any Canvas with maximum fit & ZERO clipping."""
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 80 or ch < 36:
            return last_fit_key

        text_val = value or "00:00"
        shape = "0:00:00" if text_val.count(":") == 2 else ("-00:00" if text_val.startswith("-") else "00:00")
        fit_key = (cw, ch, shape)

        if force or fit_key != last_fit_key:
            last_fit_key = fit_key
            avail_w = max(80, int(cw * 0.97))
            avail_h = max(32, int(ch * 0.94))

            lo, hi = 16, 720
            best = 16
            while lo <= hi:
                mid = (lo + hi) // 2
                font_obj.configure(size=mid)
                digit_w = max(font_obj.measure(d) for d in "0123456789")
                colon_w = max(int(digit_w * 0.36), font_obj.measure(":"))
                minus_w = max(int(digit_w * 0.50), font_obj.measure("-"))
                total_w = sum(
                    colon_w if c == ":" else (minus_w if c == "-" else digit_w)
                    for c in shape
                )
                cap_h = font_obj.metrics("ascent") * 0.74
                if total_w <= avail_w and cap_h <= avail_h:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            font_obj.configure(size=best)

        canvas.delete("all")
        digit_w = max(font_obj.measure(d) for d in "0123456789")
        colon_w = max(int(digit_w * 0.36), font_obj.measure(":"))
        minus_w = max(int(digit_w * 0.50), font_obj.measure("-"))
        widths = [
            colon_w if c == ":" else (minus_w if c == "-" else digit_w)
            for c in text_val
        ]
        total_w = sum(widths)
        x = (cw - total_w) / 2.0
        descent = font_obj.metrics("descent")
        y = ch / 2.0 - descent * 0.35

        for ch_str, slot_w in zip(text_val, widths):
            canvas.create_text(
                x + slot_w / 2.0,
                y,
                text=ch_str,
                font=font_obj,
                fill=color,
                anchor="center",
            )
            x += slot_w
        return last_fit_key

    def _render_timer_text(
        self,
        text: str | None = None,
        color: str | None = None,
        force: bool = False,
    ) -> None:
        """Render the countdown clock on the main Canvas and sync Stage Display if open."""
        if text is not None:
            self._timer_text_value = text
        if color is not None:
            self._timer_text_color = color

        self._last_timer_fit_key = self._render_clock_on_canvas(
            self.timer_canvas,
            self._timer_font,
            self._last_timer_fit_key,
            self._timer_text_value,
            self._timer_text_color,
            force=force,
        )
        if self._stage_window is not None and self._stage_window.winfo_exists():
            if self._stage_timer_canvas is not None and self._stage_font is not None:
                self._stage_last_fit_key = self._render_clock_on_canvas(
                    self._stage_timer_canvas,
                    self._stage_font,
                    self._stage_last_fit_key,
                    self._timer_text_value,
                    self._timer_text_color,
                    force=force,
                )

    # -----------------------------------------------------------------------
    # Timing Core (Drift-Free Monotonic)
    # -----------------------------------------------------------------------
    def _current_elapsed(self) -> float:
        if self.running and not self.paused and self.run_started_at is not None:
            return self.phase_accumulated + (time.monotonic() - self.run_started_at)
        return self.phase_accumulated

    def _current_duration(self) -> int:
        if self.phase == Phase.TALK:
            return self.talk_duration
        if self.phase == Phase.QA:
            return self.qa_duration
        if self.phase == Phase.BUFFER:
            return self.buffer_duration
        return 0

    def _current_warning(self) -> int:
        if self.phase == Phase.TALK:
            return self.talk_warning
        if self.phase == Phase.QA:
            return self.qa_warning
        return 0

    def _cancel_jobs(self) -> None:
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None
        self._stop_blink()

    def _schedule_tick(self) -> None:
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
        self._timer_job = self.root.after(100, self._tick)

    def _tick(self) -> None:
        self._timer_job = None
        if not self.running or self.paused:
            return
        self._refresh_display()
        self._schedule_tick()

    # -----------------------------------------------------------------------
    # Settings & Controls
    # -----------------------------------------------------------------------
    def _on_duration_edited(self) -> None:
        if self.phase == Phase.READY:
            self._update_ready_preview()
            self._refresh_display()

    def _update_ready_preview(self) -> None:
        self.talk_duration = parse_minutes_to_seconds(self.talk_var.get())
        self.talk_warning = parse_minutes_to_seconds(self.talk_warn_var.get())
        self.qa_duration = parse_minutes_to_seconds(self.qa_var.get())
        self.qa_warning = parse_minutes_to_seconds(self.qa_warn_var.get())
        self.buffer_duration = parse_minutes_to_seconds(self.buffer_var.get())

    def apply_preset(self, talk_min: float, qa_min: float) -> None:
        if self.phase in (Phase.TALK, Phase.QA):
            return
        talk_warn, qa_warn = compute_preset_warnings(talk_min, qa_min)
        self.talk_var.set(format_min_chip(talk_min))
        self.qa_var.set(format_min_chip(qa_min))
        self.talk_warn_var.set(talk_warn)
        self.qa_warn_var.set(qa_warn)
        if self.phase == Phase.DONE:
            self.phase = Phase.READY
        self._update_ready_preview()
        self._refresh_display()
        self._save_config()

    def _set_settings_locked(self, locked: bool) -> None:
        state = "disabled" if locked else "normal"
        for entry in self._entry_widgets:
            entry.configure(state=state)
        for btn in self._preset_buttons:
            btn.configure(state=state)
            if locked:
                btn.configure(bg="#161E2E")
            else:
                btn.configure(bg=getattr(btn, "_normal_bg", BG_INPUT))

    def toggle_pause_only(self) -> None:
        """Pause or resume active TALK, Q&A, or BUFFER phase (no-op on READY/DONE)."""
        if self.phase not in (Phase.TALK, Phase.QA, Phase.BUFFER):
            return
        self.toggle_start_pause()

    def _update_start_button(self) -> None:
        if self.phase in (Phase.TALK, Phase.QA, Phase.BUFFER):
            if self.paused:
                self.start_btn.configure(text="Resume (Enter)", bg=COLOR_ACCENT, fg=TEXT_PRIMARY)
                self.start_btn._normal_bg = COLOR_ACCENT  # type: ignore[attr-defined]
            else:
                self.start_btn.configure(text="Pause (Enter)", bg=COLOR_WARN, fg=BG_MAIN)
                self.start_btn._normal_bg = COLOR_WARN  # type: ignore[attr-defined]
        else:
            self.start_btn.configure(text="Start (Enter)", bg=COLOR_BTN_PRIMARY, fg=TEXT_PRIMARY)
            self.start_btn._normal_bg = COLOR_BTN_PRIMARY  # type: ignore[attr-defined]

    def toggle_start_pause(self) -> None:
        self.root.focus_set()
        if self.phase in (Phase.READY, Phase.DONE):
            self._start_session()
            return

        if not self.paused:
            # Pause
            self.phase_accumulated = self._current_elapsed()
            self.run_started_at = None
            self.paused = True
            self._cancel_jobs()
            self._refresh_display()
        else:
            # Resume
            self.run_started_at = time.monotonic()
            self.paused = False
            self._refresh_display()
            self._schedule_tick()

    def _start_session(self) -> None:
        self._update_ready_preview()
        if self.talk_duration <= 0 and self.qa_duration <= 0:
            self._show_notice("Enter a Talk or Q&A duration greater than 0 min.", COLOR_WARN)
            return

        self.talk_elapsed_final = 0
        self.qa_elapsed_final = 0
        self._save_config()
        self._set_settings_locked(True)

        if self.talk_duration > 0:
            self._enter_phase(Phase.TALK)
        else:
            self._enter_phase(Phase.QA)

    def _enter_phase(self, phase: Phase) -> None:
        self._cancel_jobs()
        self.phase = phase
        self.phase_accumulated = 0.0
        self._warn_alerted = False
        self._overtime_alerted = False
        self._current_alert_level = "normal"

        if phase in (Phase.TALK, Phase.QA, Phase.BUFFER):
            self.running = True
            self.paused = False
            self.run_started_at = time.monotonic()
            self.phase_started_wall = datetime.now()
            self._current_alert_level = "buffer" if phase == Phase.BUFFER else "normal"
            self._refresh_display()
            self._schedule_tick()
        elif phase == Phase.DONE:
            self.running = False
            self.paused = False
            self.run_started_at = None
            self.phase_started_wall = None
            self._set_settings_locked(False)
            self._refresh_display()
        else:
            self.running = False
            self.paused = False
            self.run_started_at = None
            self.phase_started_wall = None
            self._set_settings_locked(False)
            self._refresh_display()

    def _has_next_speaker(self) -> bool:
        return bool(self.queue) and self.queue_index + 1 < len(self.queue)

    def _load_speaker(self, index: int, auto_start: bool = False) -> None:
        if not (0 <= index < len(self.queue)):
            return
        self.queue_index = index
        item = self.queue[index]
        self.title_var.set(item.title)
        self.talk_var.set(item.talk_min)
        self.talk_warn_var.set(item.talk_warn_min)
        self.qa_var.set(item.qa_min)
        self.qa_warn_var.set(item.qa_warn_min)
        self.buffer_var.set(item.buffer_min)
        self._update_ready_preview()
        self._update_queue_button()
        self._refresh_queue_window()
        if auto_start:
            self._start_session()
        else:
            self._enter_phase(Phase.READY)

    def _finish_current_speaker(self) -> None:
        """Record completed speaker and either enter BUFFER -> next speaker or DONE."""
        if 0 <= self.queue_index < len(self.queue):
            self.queue[self.queue_index].done = True
            self._save_queue()
            self._refresh_queue_window()
        self._record_session()
        if self._has_next_speaker():
            next_item = self.queue[self.queue_index + 1]
            # Use current speaker's buffer setting (or global buffer_var)
            buf_sec = parse_minutes_to_seconds(self.buffer_var.get())
            if buf_sec > 0:
                self.buffer_duration = buf_sec
                self._play_chime("transition")
                self._enter_phase(Phase.BUFFER)
            else:
                self._play_chime("transition")
                self._load_speaker(self.queue_index + 1, auto_start=False)
                self._show_notice(f"Loaded next speaker: {next_item.title}", COLOR_READY)
        else:
            self._play_chime("done")
            self._enter_phase(Phase.DONE)

    def next_phase(self) -> None:
        self.root.focus_set()
        if self.phase == Phase.READY:
            self._start_session()
        elif self.phase == Phase.TALK:
            self.talk_elapsed_final = int(round(self._current_elapsed()))
            if self.qa_duration > 0:
                self._play_chime("transition")
                self._enter_phase(Phase.QA)
            else:
                self._finish_current_speaker()
        elif self.phase == Phase.QA:
            self.qa_elapsed_final = int(round(self._current_elapsed()))
            self._finish_current_speaker()
        elif self.phase == Phase.BUFFER:
            if self._has_next_speaker():
                self._load_speaker(self.queue_index + 1, auto_start=False)
            else:
                self._enter_phase(Phase.DONE)
        elif self.phase == Phase.DONE:
            self.reset()

    def reset(self) -> None:
        self.root.focus_set()
        self._cancel_jobs()
        if self._notice_job is not None:
            self.root.after_cancel(self._notice_job)
            self._notice_job = None
        self.phase = Phase.READY
        self.running = False
        self.paused = False
        self.run_started_at = None
        self.phase_started_wall = None
        self.phase_accumulated = 0.0
        self.talk_elapsed_final = 0
        self.qa_elapsed_final = 0
        self._warn_alerted = False
        self._overtime_alerted = False
        self._current_alert_level = "ready"
        self.stage.configure(highlightbackground=BG_MAIN)
        self._set_settings_locked(False)
        self._update_ready_preview()
        self._refresh_display()
        self._sync_mini_timer()
        self._update_web_state()

    def adjust_current_duration(self, delta_seconds: int) -> None:
        if self.phase == Phase.TALK:
            self.talk_duration = max(10, self.talk_duration + delta_seconds)
            if self.talk_duration - self._current_elapsed() > 0:
                self._overtime_alerted = False
            if self.talk_duration - self._current_elapsed() > self.talk_warning:
                self._warn_alerted = False
            self._show_notice(f"Talk adjusted {'+' if delta_seconds > 0 else ''}{delta_seconds}s", COLOR_READY)
            self._refresh_display()
        elif self.phase == Phase.QA:
            self.qa_duration = max(10, self.qa_duration + delta_seconds)
            if self.qa_duration - self._current_elapsed() > 0:
                self._overtime_alerted = False
            if self.qa_duration - self._current_elapsed() > self.qa_warning:
                self._warn_alerted = False
            self._show_notice(f"Q&A adjusted {'+' if delta_seconds > 0 else ''}{delta_seconds}s", COLOR_READY)
            self._refresh_display()
        elif self.phase == Phase.BUFFER:
            self.buffer_duration = max(10, self.buffer_duration + delta_seconds)
            self._show_notice(f"Buffer adjusted {'+' if delta_seconds > 0 else ''}{delta_seconds}s", COLOR_BUFFER)
            self._refresh_display()

    def toggle_sound(self) -> None:
        self.sound_enabled = not self.sound_enabled
        self._update_toggle_buttons()
        self._save_config()

    def test_sound(self) -> None:
        """Play a short test chime regardless of mute state so moderators can verify volume."""
        prev = self.sound_enabled
        self.sound_enabled = True
        self._play_chime("transition")
        self.sound_enabled = prev
        self._show_notice("Sound test played", COLOR_READY)

    def toggle_chrome_visibility(self) -> None:
        """Toggle Clean Presentation Mode (hides top and bottom bars to maximize clock)."""
        self.chrome_hidden = not self.chrome_hidden
        if self.chrome_hidden:
            self.top_bar.pack_forget()
            self.bottom_bar.pack_forget()
            self.show_ui_btn.place(relx=1.0, rely=0.0, anchor="ne", x=-8, y=8)
            self.show_ui_btn.lift()
        else:
            self.show_ui_btn.place_forget()
            self.top_bar.pack(before=self.stage, fill="x", padx=12, pady=(8, 0))
            self.bottom_bar.pack(after=self.stage, fill="x", padx=12, pady=(0, 8))
        self.root.update_idletasks()
        self._schedule_resize_update()

    def toggle_always_on_top(self) -> None:
        self.always_on_top = not self.always_on_top
        self.root.attributes("-topmost", self.always_on_top)
        if self._log_window is not None and self._log_window.winfo_exists():
            self._log_window.attributes("-topmost", self.always_on_top)
        if self._queue_window is not None and self._queue_window.winfo_exists():
            self._queue_window.attributes("-topmost", self.always_on_top)
        if self._settings_window is not None and self._settings_window.winfo_exists():
            self._settings_window.attributes("-topmost", self.always_on_top)
        self._update_toggle_buttons()
        self._save_config()

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        self._update_toggle_buttons()

    def exit_fullscreen(self) -> None:
        focused = self.root.focus_get()
        if self.msg_entry is not None and focused == self.msg_entry:
            self.root.focus_set()
            return
        if self.chrome_hidden:
            self.toggle_chrome_visibility()
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)
            self._update_toggle_buttons()

    def _update_toggle_buttons(self) -> None:
        sound_text = "Sound (M)" if self.sound_enabled else "Muted (M)"
        self.sound_btn.configure(
            text=sound_text,
            fg=COLOR_NORMAL if self.sound_enabled else TEXT_MUTED,
        )
        top_text = "Pin: ON (T)" if self.always_on_top else "Pin (T)"
        self.top_btn.configure(
            text=top_text,
            fg=COLOR_READY if self.always_on_top else TEXT_MUTED,
        )
        full_text = "Win (F)" if self.fullscreen else "Full (F)"
        self.full_btn.configure(text=full_text)
        if self.stage_btn is not None:
            stage_open = self._stage_window is not None and self._stage_window.winfo_exists()
            self.stage_btn.configure(
                text="Stage: ON (D)" if stage_open else "Stage (D)",
                fg=COLOR_READY if stage_open else TEXT_SECONDARY,
            )
        self._settings_sound_var.set(self.sound_enabled)
        self._settings_pin_var.set(self.always_on_top)
        if self._settings_stage_btn is not None and self._settings_stage_btn.winfo_exists():
            stage_open = self._stage_window is not None and self._stage_window.winfo_exists()
            self._settings_stage_btn.configure(
                text="Close Stage Display (D)" if stage_open else "Open Stage Display (D)"
            )
        mini_open = self._mini_window is not None and self._mini_window.winfo_exists()
        self._mini_timer_var.set(mini_open)
        if self._settings_mini_btn is not None and self._settings_mini_btn.winfo_exists():
            self._settings_mini_btn.configure(
                text="Close Mini Timer (I)" if mini_open else "Open Mini Timer (I)"
            )
        self._web_mirror_var.set(self._web_server is not None)
        active_url = self._active_mirror_url()
        if hasattr(self, "mirror_link_bar"):
            if active_url:
                if not self.mirror_link_bar.winfo_ismapped():
                    self.mirror_link_bar.pack(side="right", padx=(8, 0))
            else:
                if self.mirror_link_bar.winfo_ismapped():
                    self.mirror_link_bar.pack_forget()
        if self._web_url_label is not None and self._web_url_label.winfo_exists():
            if self._web_server is not None:
                self._web_url_label.configure(
                    text=f"LAN: http://{get_local_ip()}:{self._web_port}",
                    fg=COLOR_NORMAL,
                )
            else:
                self._web_url_label.configure(
                    text="Stopped",
                    fg=TEXT_MUTED,
                )
        cf_running = self._cf_proc is not None and self._cf_proc.poll() is None
        cf_ready = bool(self._cf_url and self._cf_ready)
        cf_verifying = bool(self._cf_url and self._cf_verifying)
        cf_failed = bool(self._cf_url and self._cf_failed)
        pg_running = self._pg_proc is not None and self._pg_proc.poll() is None
        pg_ready = bool(self._pg_url)
        pub_url = self._active_public_url()
        if hasattr(self, "mirror_cf_btn") and self.mirror_cf_btn.winfo_exists():
            if cf_ready or pg_ready:
                self.mirror_cf_btn.configure(text="● Online", bg="#064E3B", fg=COLOR_NORMAL)
                self.mirror_cf_btn._normal_bg = "#064E3B"  # type: ignore[attr-defined]
            elif cf_failed:
                self.mirror_cf_btn.configure(text="Not working", bg="#450A0A", fg=COLOR_URGENT)
                self.mirror_cf_btn._normal_bg = "#450A0A"  # type: ignore[attr-defined]
            elif cf_verifying or cf_running or pg_running:
                self.mirror_cf_btn.configure(text="Starting...", bg=BG_INPUT, fg=COLOR_WARN)
                self.mirror_cf_btn._normal_bg = BG_INPUT  # type: ignore[attr-defined]
            else:
                self.mirror_cf_btn.configure(text="Online ▾", bg=BG_INPUT, fg=TEXT_SECONDARY)
                self.mirror_cf_btn._normal_bg = BG_INPUT  # type: ignore[attr-defined]
        if self._queue_cf_btn is not None and self._queue_cf_btn.winfo_exists():
            if cf_ready:
                self._queue_cf_btn.configure(text="Stop CF", bg="#064E3B", fg=COLOR_NORMAL)
            elif cf_failed:
                self._queue_cf_btn.configure(text="Stop CF", bg="#450A0A", fg=COLOR_URGENT)
            elif pg_ready:
                self._queue_cf_btn.configure(text="Stop PG", bg="#064E3B", fg=COLOR_NORMAL)
            elif cf_verifying or cf_running:
                self._queue_cf_btn.configure(text="Starting CF...", bg=BG_INPUT, fg=COLOR_WARN)
            elif pg_running:
                self._queue_cf_btn.configure(text="Starting PG...", bg=BG_INPUT, fg=COLOR_WARN)
            else:
                self._queue_cf_btn.configure(text="Public (CF)", bg=BG_INPUT, fg=TEXT_SECONDARY)
        if self._queue_cf_status_lbl is not None and self._queue_cf_status_lbl.winfo_exists():
            if cf_ready:
                self._queue_cf_status_lbl.configure(text="CF Ready", fg=COLOR_NORMAL)
            elif cf_failed:
                self._queue_cf_status_lbl.configure(text="Not working", fg=COLOR_URGENT)
            elif pg_ready:
                self._queue_cf_status_lbl.configure(text="Pinggy Ready", fg=COLOR_NORMAL)
            elif cf_verifying:
                self._queue_cf_status_lbl.configure(text="Verifying DNS...", fg=COLOR_WARN)
            elif cf_running:
                self._queue_cf_status_lbl.configure(text="Starting CF...", fg=COLOR_WARN)
            elif pg_running:
                self._queue_cf_status_lbl.configure(text="Starting Pinggy...", fg=COLOR_WARN)
            else:
                self._queue_cf_status_lbl.configure(text="LAN only", fg=TEXT_MUTED)
        if self._cf_btn is not None and self._cf_btn.winfo_exists():
            self._cf_btn.configure(
                text="Stop Cloudflare" if cf_running else "Cloudflare Tunnel"
            )
        if self._pg_btn is not None and self._pg_btn.winfo_exists():
            self._pg_btn.configure(
                text="Stop Pinggy" if pg_running else "Pinggy (SSH)"
            )
        if self._cf_copy_btn is not None and self._cf_copy_btn.winfo_exists():
            self._cf_copy_btn.configure(state="normal" if pub_url else "disabled")
        if self._cf_status_label is not None and self._cf_status_label.winfo_exists():
            if pg_ready:
                self._cf_status_label.configure(text=f"Public (Pinggy): {self._pg_url}", fg=COLOR_READY)
            elif pg_running:
                self._cf_status_label.configure(text="Starting Pinggy SSH tunnel...", fg=COLOR_WARN)
            elif cf_ready:
                self._cf_status_label.configure(text=f"Public (CF): {self._cf_url}", fg=COLOR_READY)
            elif cf_failed:
                self._cf_status_label.configure(
                    text="Not working please use SSH instead", fg=COLOR_URGENT
                )
            elif cf_verifying:
                self._cf_status_label.configure(
                    text="Verifying CF DNS (~10s)... wait before sharing", fg=COLOR_WARN
                )
            elif cf_running:
                self._cf_status_label.configure(text="Starting Cloudflare tunnel...", fg=COLOR_WARN)
            elif self._find_cloudflared() is None and self._find_ssh() is None:
                self._cf_status_label.configure(
                    text="Optional: install cloudflared or OpenSSH",
                    fg=TEXT_MUTED,
                )
            else:
                self._cf_status_label.configure(text="Public link stopped", fg=TEXT_MUTED)

    # -----------------------------------------------------------------------
    # Visual Updates & Progress Bar
    # -----------------------------------------------------------------------
    def _refresh_title_banner(self) -> None:
        self._update_active_link_button()
        title = self.title_var.get().strip()
        if title:
            self.banner_title_label.configure(text=title)
            if not self.banner_title_label.winfo_ismapped():
                self.banner_title_label.pack(before=self.badge_col, pady=(4, 2))
                self._schedule_resize_update()
        else:
            if self.banner_title_label.winfo_ismapped():
                self.banner_title_label.pack_forget()
                self._schedule_resize_update()

    def _session_end_suffix(self, current_remaining: float) -> str:
        """Return compact whole-session ETA suffix when a speaker queue is active."""
        if not self.queue or not (0 <= self.queue_index < len(self.queue)):
            return ""
        rem_total = compute_remaining_session_seconds(
            self.queue,
            self.queue_index,
            self.phase,
            current_remaining,
            self.qa_duration,
            self.buffer_duration,
        )
        eta = datetime.now() + timedelta(seconds=rem_total)
        return f"  •  Session Ends ~{eta.strftime('%H:%M')}"

    def _refresh_display(self) -> None:
        self._refresh_title_banner()
        self._update_start_button()

        if self.phase == Phase.READY:
            preview = self.talk_duration if self.talk_duration > 0 else self.qa_duration
            preview_text = format_time(preview)
            self.phase_badge.configure(text="READY", bg=COLOR_READY, fg=BG_MAIN)
            self._set_status_badge("")
            self._render_timer_text(preview_text, TEXT_PRIMARY)
            self.stage.configure(highlightbackground=BG_MAIN)
            self.start_btn.configure(text="Start (Enter)")
            self.elapsed_meta_label.configure(
                text=f"Talk {format_time(self.talk_duration)}  •  Q&A {format_time(self.qa_duration)}"
            )
            self.end_time_label.configure(
                text=f"Buffer {format_time(self.buffer_duration)}" if self._has_next_speaker() else ""
            )
            if self._notice_job is None:
                if self.queue and 0 <= self.queue_index < len(self.queue):
                    next_hint = (
                        f"  •  Next: {self.queue[self.queue_index + 1].title}"
                        if self._has_next_speaker()
                        else "  •  Last speaker"
                    )
                    self.summary_label.configure(
                        text=f"Queue {self.queue_index + 1}/{len(self.queue)}{next_hint}{self._session_end_suffix(preview)}  •  Press Enter",
                        fg=TEXT_SECONDARY,
                    )
                else:
                    self.summary_label.configure(text="Press Enter to begin", fg=TEXT_MUTED)
            self._stop_blink()
            self._draw_progress_bar(ratio=1.0, color=COLOR_READY, duration=preview, warning=self.talk_warning if self.talk_duration > 0 else self.qa_warning)
            return

        if self.phase == Phase.BUFFER:
            duration = self.buffer_duration
            elapsed = self._current_elapsed()
            remaining = duration - elapsed
            if remaining <= 0 and not self.paused:
                # Buffer complete -> auto-load next speaker
                self._play_chime("transition")
                auto_start = bool(self.auto_start_var.get())
                if self._has_next_speaker():
                    self._load_speaker(self.queue_index + 1, auto_start=auto_start)
                    if not auto_start:
                        self._show_notice(
                            f"Up next ready: {self.title_var.get()} (Press Enter)", COLOR_READY
                        )
                else:
                    self._enter_phase(Phase.DONE)
                return

            next_name = self.queue[self.queue_index + 1].title if self._has_next_speaker() else ""
            remaining_text = format_time(max(0.0, remaining))
            self.phase_badge.configure(text="BUFFER", bg=COLOR_BUFFER, fg=TEXT_PRIMARY)
            self.start_btn.configure(text="Resume (Enter)" if self.paused else "Pause (Enter)")
            self._set_status_badge("PAUSED" if self.paused else "NEXT SPEAKER", bg=COLOR_ACCENT if self.paused else COLOR_BUFFER, fg=TEXT_PRIMARY)
            self._stop_blink()
            self._render_timer_text(remaining_text, TEXT_PRIMARY)
            self.stage.configure(highlightbackground=COLOR_ACCENT if self.paused else COLOR_BUFFER)
            started_str = (
                f"Started {self.phase_started_wall.strftime('%H:%M:%S')}  •  "
                if self.phase_started_wall is not None
                else ""
            )
            self.elapsed_meta_label.configure(
                text=f"{started_str}Elapsed {format_time(elapsed)} / {format_time(duration)}"
            )
            if self.running and not self.paused and remaining >= 0:
                eta = datetime.now() + timedelta(seconds=remaining)
                self.end_time_label.configure(text=f"Starts at {eta.strftime('%H:%M:%S')}")
            else:
                self.end_time_label.configure(text="Paused")
            if self._notice_job is None:
                if self.paused:
                    self.summary_label.configure(
                        text=f"Up Next ({self.queue_index + 2}/{len(self.queue)}): {next_name}  •  Press any key to resume  •  N to skip",
                        fg=TEXT_SECONDARY,
                    )
                else:
                    self.summary_label.configure(
                        text=f"Up Next ({self.queue_index + 2}/{len(self.queue)}): {next_name}  •  Press Enter to pause  •  N to skip buffer",
                        fg=TEXT_SECONDARY,
                    )
            ratio = max(0.0, min(1.0, 1.0 - elapsed / duration)) if duration > 0 else 0.0
            self._draw_progress_bar(ratio=ratio, color=COLOR_BUFFER, duration=duration, warning=0)
            return

        if self.phase == Phase.DONE:
            self.phase_badge.configure(text="DONE", bg=COLOR_DONE, fg=BG_MAIN)
            self._set_status_badge("")
            self._render_timer_text("00:00", TEXT_PRIMARY)
            self.stage.configure(highlightbackground=BG_MAIN)
            self.start_btn.configure(text="Start (Enter)")
            self.elapsed_meta_label.configure(text="Session completed")
            self.end_time_label.configure(text="")
            if self.history:
                self.summary_label.configure(text=self.history[-1].summary_line(), fg=TEXT_SECONDARY)
            self._stop_blink()
            self._draw_progress_bar(ratio=0.0, color=COLOR_DONE, duration=1, warning=0)
            return

        # Active phase: TALK or QA
        duration = self._current_duration()
        warning = self._current_warning()
        elapsed = self._current_elapsed()
        remaining = duration - elapsed
        remaining_text = format_time(remaining)

        self.phase_badge.configure(text=self.phase.value)
        self.start_btn.configure(text="Resume (Enter)" if self.paused else "Pause (Enter)")

        # Determine semantic color & alerts (crisp white digits in normal state)
        if remaining < 0:
            alert_level = "urgent"
            digit_color = COLOR_URGENT
            bar_color = COLOR_URGENT
            badge_bg = COLOR_URGENT
            if not self._overtime_alerted and not self.paused:
                self._overtime_alerted = True
                self._play_chime("overtime")
        elif warning > 0 and remaining <= warning:
            alert_level = "warn"
            digit_color = COLOR_WARN
            bar_color = COLOR_WARN
            badge_bg = COLOR_WARN
            if not self._warn_alerted and not self.paused:
                self._warn_alerted = True
                self._play_chime("warning")
        else:
            alert_level = "normal"
            digit_color = TEXT_PRIMARY
            bar_color = COLOR_NORMAL
            badge_bg = COLOR_NORMAL

        self._current_alert_level = alert_level
        self.phase_badge.configure(bg=badge_bg, fg=BG_MAIN)

        if self.paused:
            self._set_status_badge("PAUSED", bg=COLOR_ACCENT, fg=TEXT_PRIMARY)
            self._stop_blink()
            self._render_timer_text(remaining_text, digit_color)
            self.stage.configure(highlightbackground=COLOR_ACCENT)
        elif alert_level == "urgent":
            self._set_status_badge("OVERTIME", bg=COLOR_URGENT, fg=TEXT_PRIMARY)
            self._render_timer_text(remaining_text, digit_color if not self._blink_state else COLOR_URGENT_SOFT)
            self._start_blink()
        elif alert_level == "warn":
            self._set_status_badge("WARNING", bg=COLOR_WARN, fg=BG_MAIN)
            self._render_timer_text(remaining_text, digit_color if not self._blink_state else COLOR_WARN_SOFT)
            self._start_blink()
        else:
            self._set_status_badge("")
            self._stop_blink()
            self._render_timer_text(remaining_text, digit_color)
            self.stage.configure(highlightbackground=BG_MAIN)

        started_str = (
            f"Started {self.phase_started_wall.strftime('%H:%M:%S')}  •  "
            if self.phase_started_wall is not None
            else ""
        )
        self.elapsed_meta_label.configure(
            text=f"{started_str}Elapsed {format_time(elapsed)} / {format_time(duration)}"
        )

        if self.running and not self.paused and remaining >= 0:
            eta = datetime.now() + timedelta(seconds=remaining)
            self.end_time_label.configure(text=f"Ends at {eta.strftime('%H:%M:%S')}")
        elif remaining < 0:
            self.end_time_label.configure(text=f"Over by {format_time(-remaining)}")
        else:
            self.end_time_label.configure(text="Paused")

        if self._notice_job is None:
            session_eta = self._session_end_suffix(remaining)
            if self.paused:
                self.summary_label.configure(
                    text=f"Paused{session_eta}   •   Press any key to resume   •   N to advance",
                    fg=TEXT_SECONDARY,
                )
            elif self.phase == Phase.TALK and self.qa_duration > 0:
                self.summary_label.configure(
                    text=f"Next: Q&A ({format_time(self.qa_duration)}){session_eta}   •   Press Enter to pause   •   N to advance",
                    fg=TEXT_MUTED,
                )
            elif self.phase == Phase.QA:
                self.summary_label.configure(
                    text=f"Talk logged: {format_time(self.talk_elapsed_final)}{session_eta}   •   Press Enter to pause   •   N to finish",
                    fg=TEXT_MUTED,
                )
            else:
                self.summary_label.configure(text=f"Press Enter to pause   •   N to finish{session_eta}", fg=TEXT_MUTED)

        ratio = max(0.0, min(1.0, 1.0 - elapsed / duration)) if duration > 0 else 0.0
        self._draw_progress_bar(ratio=ratio, color=bar_color, duration=duration, warning=warning)

    def _set_status_badge(self, text: str, bg: str = COLOR_WARN, fg: str = BG_MAIN) -> None:
        if text:
            self.status_badge.configure(text=text, bg=bg, fg=fg)
            if not self.status_badge.winfo_ismapped():
                self.status_badge.pack(anchor="center", expand=True)
        else:
            if self.status_badge.winfo_ismapped():
                self.status_badge.pack_forget()

    def _draw_progress_on_canvas(
        self,
        canvas: tk.Canvas,
        ratio: float,
        color: str,
        duration: int,
        warning: int,
    ) -> None:
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 6:
            return

        canvas.delete("all")
        canvas.create_rectangle(0, 0, w, h, fill=BG_TRACK, outline=BORDER, width=1)

        fill_w = int(w * max(0.0, min(1.0, ratio)))
        if fill_w > 0:
            canvas.create_rectangle(1, 1, max(2, fill_w - 1), h - 1, fill=color, outline="")

        if duration >= 20:
            half_x = int(w * 0.5)
            canvas.create_line(half_x, 0, half_x, h, fill="#64748B", width=1, dash=(3, 2))

        if duration > 0 and 0 < warning < duration:
            warn_x = int(w * (warning / duration))
            canvas.create_line(warn_x, 0, warn_x, h, fill=COLOR_WARN, width=4)

    def _draw_progress_bar(
        self,
        ratio: float | None = None,
        color: str | None = None,
        duration: int | None = None,
        warning: int | None = None,
    ) -> None:
        if ratio is None:
            if self.phase == Phase.READY:
                ratio, color = 1.0, COLOR_READY
                duration = self.talk_duration or self.qa_duration
                warning = self.talk_warning if self.talk_duration > 0 else self.qa_warning
            elif self.phase == Phase.BUFFER:
                duration = self.buffer_duration
                elapsed = self._current_elapsed()
                ratio = max(0.0, min(1.0, 1.0 - elapsed / duration)) if duration > 0 else 0.0
                color, warning = COLOR_BUFFER, 0
            elif self.phase == Phase.DONE:
                ratio, color, duration, warning = 0.0, COLOR_DONE, 1, 0
            else:
                duration = self._current_duration()
                warning = self._current_warning()
                elapsed = self._current_elapsed()
                ratio = max(0.0, min(1.0, 1.0 - elapsed / duration)) if duration > 0 else 0.0
                if duration - elapsed < 0:
                    color = COLOR_URGENT
                elif warning > 0 and duration - elapsed <= warning:
                    color = COLOR_WARN
                else:
                    color = COLOR_NORMAL

        color = color or COLOR_NORMAL
        duration = duration or 0
        warning = warning or 0

        self._draw_progress_on_canvas(self.progress_canvas, ratio, color, duration, warning)
        self._web_last_ratio = ratio
        self._web_last_bar_color = color
        self._web_last_warn_ratio = (warning / duration) if (duration > 0 and 0 < warning < duration) else 0.0
        self._web_last_show_half = bool(duration >= 20)
        if (
            self._stage_window is not None
            and self._stage_window.winfo_exists()
            and self._stage_progress_canvas is not None
        ):
            self._draw_progress_on_canvas(self._stage_progress_canvas, ratio, color, duration, warning)
        self._sync_stage_display()
        self._sync_mini_timer()
        self._update_web_state()

    # -----------------------------------------------------------------------
    # Subtle Pulsing Alert (replaces harsh strobe)
    # -----------------------------------------------------------------------
    def _start_blink(self) -> None:
        if self._blink_job is not None:
            return
        self._blink_step()

    def _blink_step(self) -> None:
        self._blink_job = None
        if not self.running or self.paused or self._current_alert_level not in ("warn", "urgent"):
            return

        self._blink_state = not self._blink_state
        if self._current_alert_level == "urgent":
            fg = COLOR_URGENT if self._blink_state else COLOR_URGENT_SOFT
            border = COLOR_URGENT if self._blink_state else BG_MAIN
            delay = 480
        else:
            fg = COLOR_WARN if self._blink_state else COLOR_WARN_SOFT
            border = COLOR_WARN if self._blink_state else BG_MAIN
            delay = 650

        self._render_timer_text(color=fg)
        self.stage.configure(highlightbackground=border)
        if self._stage_frame is not None and self._stage_frame.winfo_exists():
            self._stage_frame.configure(highlightbackground=border)
        self._sync_mini_timer()
        self._update_web_state()
        self._blink_job = self.root.after(delay, self._blink_step)

    def _stop_blink(self) -> None:
        if self._blink_job is not None:
            self.root.after_cancel(self._blink_job)
            self._blink_job = None
        self._blink_state = False

    def _show_notice(self, message: str, color: str = TEXT_SECONDARY) -> None:
        if self._notice_job is not None:
            self.root.after_cancel(self._notice_job)
            self._notice_job = None
        self.summary_label.configure(text=message, fg=color)
        self._notice_job = self.root.after(2200, self._clear_notice)

    def _clear_notice(self) -> None:
        self._notice_job = None
        self._refresh_display()

    # -----------------------------------------------------------------------
    # Audio Alerts (non-blocking daemon thread)
    # -----------------------------------------------------------------------
    def _play_chime(self, kind: str) -> None:
        if not self.sound_enabled:
            return

        def worker() -> None:
            if winsound is not None:
                patterns = {
                    "warning": [(880, 140)],
                    "transition": [(660, 120), (880, 160)],
                    "overtime": [(520, 160), (520, 160)],
                    "done": [(784, 120), (988, 120), (1175, 220)],
                }
                for freq, ms in patterns.get(kind, [(800, 120)]):
                    try:
                        winsound.Beep(freq, ms)
                    except RuntimeError:
                        break
            else:
                try:
                    self.root.after(0, self.root.bell)
                except tk.TclError:
                    pass

        threading.Thread(target=worker, daemon=True).start()

    # -----------------------------------------------------------------------
    # Speaker Queue Window (Inline Table Editor + Auto-Save + Optional CSV/TXT)
    # -----------------------------------------------------------------------
    def _update_queue_button(self) -> None:
        if self.queue:
            done_cnt = sum(1 for it in self.queue if it.done)
            self.queue_btn.configure(text=f"Queue {done_cnt}/{len(self.queue)} (Q)", fg=COLOR_BUFFER)
        else:
            self.queue_btn.configure(text="Queue (Q)", fg=TEXT_PRIMARY)

    def _configure_queue_tree_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Queue.Treeview",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            fieldbackground=BG_CARD,
            borderwidth=0,
            rowheight=32,
            font=(UI_FONT, 11),
        )
        style.configure(
            "Queue.Treeview.Heading",
            background=BG_INPUT,
            foreground=TEXT_SECONDARY,
            borderwidth=1,
            relief="flat",
            padding=(6, 6),
            font=(UI_FONT, 11, "bold"),
        )
        style.map(
            "Queue.Treeview",
            background=[("selected", COLOR_ACCENT)],
            foreground=[("selected", TEXT_PRIMARY)],
        )
        style.map(
            "Queue.Treeview.Heading",
            background=[("active", "#2A2A2A")],
        )

    def open_queue_window(self) -> None:
        if self._queue_window is not None and self._queue_window.winfo_exists():
            self._queue_window.attributes("-topmost", self.always_on_top)
            self._queue_window.lift()
            self._queue_window.focus_force()
            return

        self._configure_queue_tree_style()

        win = tk.Toplevel(self.root)
        win.title("Speaker Queue")
        win.configure(bg=BG_MAIN)
        win.geometry("1160x620")
        win.minsize(1060, 480)
        win.transient(self.root)
        if self.always_on_top:
            win.attributes("-topmost", True)
        self._queue_window = win

        # Header + optional upload actions
        top = tk.Frame(win, bg=BG_MAIN)
        top.pack(fill="x", padx=18, pady=(14, 10))
        tk.Label(
            top,
            text="Speaker Queue  (auto-saved)",
            font=(UI_FONT, 16, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
        ).pack(side="left")

        for text, cmd, bg, hover in [
            ("Template CSV", self._export_queue_template, BG_INPUT, "#334155"),
            ("Upload CSV / TXT", self._import_queue_file, COLOR_BTN, COLOR_BTN_HOVER),
        ]:
            b = tk.Button(
                top,
                text=text,
                command=cmd,
                font=(UI_FONT, 10, "bold"),
                bg=bg,
                fg=TEXT_PRIMARY,
                activebackground=hover,
                activeforeground=TEXT_PRIMARY,
                relief="flat",
                bd=0,
                padx=12,
                pady=6,
                cursor="hand2",
            )
            self._attach_hover(b, bg, hover)
            b.pack(side="right", padx=(8, 0))

        # Buffer & auto-start bar
        buf_bar = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        buf_bar.pack(fill="x", padx=18, pady=(0, 10))
        buf_inner = tk.Frame(buf_bar, bg=BG_CARD)
        buf_inner.pack(fill="x", padx=14, pady=8)

        tk.Label(
            buf_inner,
            text="Default Buffer (min):",
            font=(UI_FONT, 11, "bold"),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
        ).pack(side="left")

        vcmd = (self.root.register(is_valid_number_input), "%P")
        buf_entry = tk.Entry(
            buf_inner,
            textvariable=self.buffer_var,
            width=6,
            justify="center",
            validate="key",
            validatecommand=vcmd,
            font=(UI_FONT, 11, "bold"),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            highlightcolor=COLOR_BUFFER,
        )
        buf_entry.pack(side="left", padx=(8, 18), ipady=3)
        self.buffer_var.trace_add("write", lambda *_: self._save_config())

        chk = tk.Checkbutton(
            buf_inner,
            text="Auto-start next speaker after buffer",
            variable=self.auto_start_var,
            command=self._save_config,
            font=(UI_FONT, 11),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            highlightthickness=0,
        )
        chk.pack(side="left")

        clear_all_btn = tk.Button(
            buf_inner,
            text="Clear Queue",
            command=self._clear_queue,
            font=(UI_FONT, 10, "bold"),
            bg=COLOR_BTN_DANGER,
            fg=TEXT_PRIMARY,
            activebackground=COLOR_BTN_DANGER_HOVER,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(clear_all_btn, COLOR_BTN_DANGER, COLOR_BTN_DANGER_HOVER)
        clear_all_btn.pack(side="right", padx=(8, 0))

        reset_done_btn = tk.Button(
            buf_inner,
            text="Reset ✓",
            command=self._reset_done_flags,
            font=(UI_FONT, 10, "bold"),
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(reset_done_btn, BG_INPUT, "#334155")
        reset_done_btn.pack(side="right")

        # Table (ttk.Treeview)
        list_frame = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        list_frame.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        cols = ("idx", "status", "title", "talk", "twarn", "qa", "qwarn", "buf", "link", "del")
        tree = ttk.Treeview(
            list_frame,
            columns=cols,
            show="headings",
            selectmode="browse",
            style="Queue.Treeview",
            yscrollcommand=scrollbar.set,
        )
        headings = [
            ("idx", "#", 46, 46, "center"),
            ("status", "State", 82, 82, "center"),
            ("title", "Speaker / Session Title", 260, 180, "w"),
            ("talk", "Talk (m)", 92, 92, "center"),
            ("twarn", "T-Warn", 86, 86, "center"),
            ("qa", "Q&A (m)", 92, 92, "center"),
            ("qwarn", "Q-Warn", 86, 86, "center"),
            ("buf", "Buffer", 80, 80, "center"),
            ("link", "Link / URL", 160, 120, "w"),
            ("del", "Del", 54, 54, "center"),
        ]
        for key, text, width, minw, anchor in headings:
            tree.heading(key, text=text, anchor="center" if anchor == "center" else "w")
            tree.column(key, width=width, minwidth=minw, anchor=anchor, stretch=(key == "title"))

        tree.tag_configure("active_row", background="#1E293B", foreground=COLOR_READY)
        tree.tag_configure("done_row", foreground="#737373")
        tree.tag_configure("online_row", foreground="#4ADE80")
        tree.pack(fill="both", expand=True, padx=6, pady=6)
        scrollbar.configure(command=tree.yview)
        tree.bind("<<TreeviewSelect>>", lambda _e: self._populate_editor_from_selection())
        tree.bind("<Double-Button-1>", self._on_queue_double_click)
        tree.bind("<Button-1>", self._on_queue_click, add="+")
        tree.bind("<Delete>", lambda _e: self._remove_queue_item())
        self._queue_tree = tree

        # Inline editor bar (Add / Edit / Apply All right inside the app)
        edit_card = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        edit_card.pack(fill="x", padx=18, pady=(0, 10))
        edit_inner = tk.Frame(edit_card, bg=BG_CARD)
        edit_inner.pack(fill="x", padx=14, pady=10)

        self._q_edit_vars = {
            "title": tk.StringVar(value=""),
            "talk": tk.StringVar(value=self.talk_var.get().strip() or "15"),
            "twarn": tk.StringVar(value=self.talk_warn_var.get().strip() or "2"),
            "qa": tk.StringVar(value=self.qa_var.get().strip() or "5"),
            "qwarn": tk.StringVar(value=self.qa_warn_var.get().strip() or "1"),
            "buf": tk.StringVar(value=self.buffer_var.get().strip() or "1"),
            "link": tk.StringVar(value=""),
        }

        def make_field(parent: tk.Widget, label: str, key: str, width: int, numeric: bool = False, expand: bool = False) -> tk.Entry:
            box = tk.Frame(parent, bg=BG_CARD)
            box.pack(side="left", fill="x" if expand else "none", expand=expand, padx=(0, 8))
            tk.Label(box, text=label, font=(UI_FONT, 9, "bold"), fg=TEXT_MUTED, bg=BG_CARD).pack(anchor="w")
            opts: dict[str, object] = {}
            if numeric:
                opts["validate"] = "key"
                opts["validatecommand"] = vcmd
                opts["justify"] = "center"
            e = tk.Entry(
                box,
                textvariable=self._q_edit_vars[key],
                width=width,
                font=(UI_FONT, 11, "bold" if numeric else "normal"),
                bg=BG_INPUT,
                fg=TEXT_PRIMARY,
                insertbackground=TEXT_PRIMARY,
                relief="flat",
                highlightbackground=BORDER,
                highlightthickness=1,
                highlightcolor=COLOR_ACCENT,
                **opts,
            )
            e.pack(fill="x", ipady=4, pady=(2, 0))
            return e

        title_e = make_field(edit_inner, "SPEAKER / TITLE", "title", 28, numeric=False, expand=True)
        make_field(edit_inner, "TALK", "talk", 6, numeric=True)
        make_field(edit_inner, "T-WARN", "twarn", 6, numeric=True)
        make_field(edit_inner, "Q&A", "qa", 6, numeric=True)
        make_field(edit_inner, "Q-WARN", "qwarn", 6, numeric=True)
        make_field(edit_inner, "BUFFER", "buf", 6, numeric=True)

        action_box = tk.Frame(edit_inner, bg=BG_CARD)
        action_box.pack(side="left", pady=(16, 0))

        for text, cmd, bg, hover, fg in [
            ("Save Edit", self._save_selected_edit, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER, TEXT_PRIMARY),
            ("+ Add New", self._add_from_editor, COLOR_NORMAL, "#059669", BG_MAIN),
            ("Apply Times to All", self._apply_times_to_all, BG_INPUT, "#334155", TEXT_SECONDARY),
        ]:
            b = tk.Button(
                action_box,
                text=text,
                command=cmd,
                font=(UI_FONT, 10, "bold"),
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground=fg,
                relief="flat",
                bd=0,
                padx=10,
                pady=6,
                cursor="hand2",
            )
            self._attach_hover(b, bg, hover)
            b.pack(side="left", padx=(0, 6))

        title_e.bind("<Return>", lambda _e: self._add_from_editor())

        # Second compact row inside inline editor for per-speaker slide/Zoom/personal URL
        link_row = tk.Frame(edit_card, bg=BG_CARD)
        link_row.pack(fill="x", padx=14, pady=(0, 10))
        tk.Label(
            link_row,
            text="LINK / URL (slides, Zoom, personal page):",
            font=(UI_FONT, 9, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(side="left", padx=(0, 8))
        link_e = tk.Entry(
            link_row,
            textvariable=self._q_edit_vars["link"],
            font=(UI_FONT, 10),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            highlightcolor=COLOR_READY,
        )
        link_e.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 8))
        open_link_btn = tk.Button(
            link_row,
            text="Open Link ↗",
            command=self._open_selected_speaker_link,
            font=(UI_FONT, 9, "bold"),
            bg=BG_INPUT,
            fg=COLOR_READY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(open_link_btn, BG_INPUT, "#334155")
        open_link_btn.pack(side="left", padx=(0, 6))
        copy_mirror_btn = tk.Button(
            link_row,
            text="Copy Mirror URL",
            command=self._copy_selected_speaker_mirror_url,
            font=(UI_FONT, 9, "bold"),
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(copy_mirror_btn, BG_INPUT, "#334155")
        copy_mirror_btn.pack(side="left", padx=(0, 6))
        copy_all_btn = tk.Button(
            link_row,
            text="Copy All Links",
            command=self._copy_all_speaker_mirror_urls,
            font=(UI_FONT, 9, "bold"),
            bg=BG_INPUT,
            fg=COLOR_READY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(copy_all_btn, BG_INPUT, "#334155")
        copy_all_btn.pack(side="left", padx=(0, 10))
        tk.Frame(link_row, bg=BORDER, width=1, height=18).pack(side="left", padx=(0, 8))
        self._queue_cf_btn = tk.Button(
            link_row,
            text="Public (CF)",
            command=self.toggle_public_tunnel,
            font=(UI_FONT, 9, "bold"),
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self._attach_hover(self._queue_cf_btn, BG_INPUT, "#334155")
        self._queue_cf_btn.pack(side="left", padx=(0, 6))
        self._queue_cf_status_lbl = tk.Label(
            link_row, text="LAN only", font=(UI_FONT, 8, "bold"), fg=TEXT_MUTED, bg=BG_MAIN
        )
        self._queue_cf_status_lbl.pack(side="left")
        self._update_toggle_buttons()

        # Bottom controls
        btn_row = tk.Frame(win, bg=BG_MAIN)
        btn_row.pack(fill="x", padx=18, pady=(0, 14))

        for text, cmd, bg, hover, side, pad in [
            ("Load Selected", self._jump_to_selected_speaker, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER, "left", (0, 8)),
            ("↑ Up", lambda: self._move_queue_item(-1), BG_INPUT, "#334155", "left", (0, 6)),
            ("↓ Down", lambda: self._move_queue_item(1), BG_INPUT, "#334155", "left", (0, 6)),
            ("Toggle ✓", self._toggle_selected_done, BG_INPUT, "#334155", "left", (0, 6)),
            ("Delete (Del)", self._remove_queue_item, BG_INPUT, "#7F1D1D", "left", (0, 0)),
            ("Close", win.destroy, COLOR_BTN, COLOR_BTN_HOVER, "right", (0, 0)),
        ]:
            b = tk.Button(
                btn_row,
                text=text,
                command=cmd,
                font=(UI_FONT, 11, "bold"),
                bg=bg,
                fg=TEXT_PRIMARY,
                activebackground=hover,
                activeforeground=TEXT_PRIMARY,
                relief="flat",
                bd=0,
                padx=12,
                pady=7,
                cursor="hand2",
            )
            self._attach_hover(b, bg, hover)
            b.pack(side=side, padx=pad)

        self._refresh_queue_window()
        win.lift()
        win.focus_force()

    def _clean_edit_num(self, key: str, fallback: str) -> str:
        val = self._q_edit_vars[key].get().strip() if key in self._q_edit_vars else ""
        return val if val and is_valid_number_input(val) and val != "." else fallback

    def _populate_editor_from_selection(self) -> None:
        idx = self._selected_queue_index()
        if idx is None or not self._q_edit_vars:
            return
        it = self.queue[idx]
        self._q_edit_vars["title"].set(it.title)
        self._q_edit_vars["talk"].set(it.talk_min)
        self._q_edit_vars["twarn"].set(it.talk_warn_min)
        self._q_edit_vars["qa"].set(it.qa_min)
        self._q_edit_vars["qwarn"].set(it.qa_warn_min)
        self._q_edit_vars["buf"].set(it.buffer_min)
        self._q_edit_vars["link"].set(it.link)

    def _add_from_editor(self) -> None:
        if not self._q_edit_vars:
            return
        name = self._q_edit_vars["title"].get().strip()
        if not name:
            return
        item = SpeakerItem(
            title=name,
            talk_min=self._clean_edit_num("talk", self.talk_var.get().strip() or "15"),
            talk_warn_min=self._clean_edit_num("twarn", self.talk_warn_var.get().strip() or "2"),
            qa_min=self._clean_edit_num("qa", self.qa_var.get().strip() or "5"),
            qa_warn_min=self._clean_edit_num("qwarn", self.qa_warn_var.get().strip() or "1"),
            buffer_min=self._clean_edit_num("buf", self.buffer_var.get().strip() or "1"),
            done=False,
            link=self._q_edit_vars["link"].get().strip(),
        )
        self.queue.append(item)
        self._save_queue()
        self._q_edit_vars["title"].set("")
        self._q_edit_vars["link"].set("")
        if self.queue_index < 0 and self.phase == Phase.READY:
            self._load_speaker(0, auto_start=False)
        else:
            self._update_queue_button()
            self._refresh_queue_window(select_index=len(self.queue) - 1)
            self._refresh_display()

    def _save_selected_edit(self) -> None:
        idx = self._selected_queue_index()
        if idx is None or not self._q_edit_vars:
            return
        name = self._q_edit_vars["title"].get().strip()
        if not name:
            return
        it = self.queue[idx]
        it.title = name
        it.talk_min = self._clean_edit_num("talk", it.talk_min)
        it.talk_warn_min = self._clean_edit_num("twarn", it.talk_warn_min)
        it.qa_min = self._clean_edit_num("qa", it.qa_min)
        it.qa_warn_min = self._clean_edit_num("qwarn", it.qa_warn_min)
        it.buffer_min = self._clean_edit_num("buf", it.buffer_min)
        it.link = self._q_edit_vars["link"].get().strip()
        self._save_queue()
        self._update_active_link_button()
        if idx == self.queue_index and self.phase == Phase.READY:
            self._load_speaker(idx, auto_start=False)
        else:
            self._refresh_queue_window(select_index=idx)
            self._refresh_display()

    def _update_active_link_button(self) -> None:
        btn = getattr(self, "speaker_link_btn", None)
        if btn is None:
            return
        link = ""
        if 0 <= self.queue_index < len(self.queue):
            link = self.queue[self.queue_index].link.strip()
        if link:
            if not btn.winfo_ismapped():
                btn.pack(side="right")
        else:
            if btn.winfo_ismapped():
                btn.pack_forget()

    def _open_url_safe(self, raw_url: str) -> None:
        url = raw_url.strip()
        if not url:
            return
        if "://" not in url:
            url = "https://" + url
        webbrowser.open(url)

    def _open_active_speaker_link(self) -> None:
        if 0 <= self.queue_index < len(self.queue) and self.queue[self.queue_index].link.strip():
            self._open_url_safe(self.queue[self.queue_index].link)

    def _open_selected_speaker_link(self) -> None:
        idx = self._selected_queue_index()
        link = self._q_edit_vars["link"].get().strip() if "link" in self._q_edit_vars else ""
        if not link and idx is not None:
            link = self.queue[idx].link.strip()
        if link:
            self._open_url_safe(link)
        else:
            self._show_notice("No link set for this speaker", TEXT_MUTED)

    def _copy_selected_speaker_mirror_url(self) -> None:
        idx = self._selected_queue_index()
        if idx is None:
            return
        pub_url = self._active_public_url()
        base = pub_url if pub_url else f"http://{get_local_ip()}:{self._web_port}"
        url = f"{base}/?speaker={idx + 1}"
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self._show_notice(f"Copied speaker #{idx + 1} mirror URL", COLOR_READY)
        if self._queue_window is not None and self._queue_window.winfo_exists():
            tip = (
                "Public link is active."
                if pub_url
                else (
                    "Cloudflare DNS is still verifying (~10s) — copied LAN link for now."
                    if (self._cf_url and self._cf_verifying)
                    else "Tip: Click 'Public (CF)' or use Pinggy (SSH) in Settings for external speakers."
                )
            )
            messagebox.showinfo(
                "Mirror URL Copied",
                f"Speaker #{idx + 1} ({self.queue[idx].title}):\n\n{url}\n\n{tip}",
                parent=self._queue_window,
            )

    def _copy_all_speaker_mirror_urls(self) -> None:
        if not self.queue:
            self._show_notice("Queue is empty", TEXT_MUTED)
            return
        pub_url = self._active_public_url()
        base = pub_url if pub_url else f"http://{get_local_ip()}:{self._web_port}"
        lines = [f"Lobby: {base}/"]
        for idx, it in enumerate(self.queue):
            lines.append(f"{idx + 1}. {it.title} — {base}/?speaker={idx + 1}")
        text = "\n".join(lines)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._show_notice(f"Copied {len(self.queue)} speaker links", COLOR_READY)
        if self._queue_window is not None and self._queue_window.winfo_exists():
            messagebox.showinfo(
                "All Speaker Links Copied",
                text
                + "\n\n"
                + (
                    "Public links are active."
                    if pub_url
                    else "LAN links copied (start Cloudflare or Pinggy SSH for external speakers)."
                ),
                parent=self._queue_window,
            )

    def _apply_times_to_all(self) -> None:
        if not self.queue or not self._q_edit_vars:
            return
        talk = self._clean_edit_num("talk", self.talk_var.get().strip() or "15")
        twarn = self._clean_edit_num("twarn", self.talk_warn_var.get().strip() or "2")
        qa = self._clean_edit_num("qa", self.qa_var.get().strip() or "5")
        qwarn = self._clean_edit_num("qwarn", self.qa_warn_var.get().strip() or "1")
        buf = self._clean_edit_num("buf", self.buffer_var.get().strip() or "1")
        for it in self.queue:
            it.talk_min = talk
            it.talk_warn_min = twarn
            it.qa_min = qa
            it.qa_warn_min = qwarn
            it.buffer_min = buf
        self._save_queue()
        if 0 <= self.queue_index < len(self.queue) and self.phase == Phase.READY:
            self._load_speaker(self.queue_index, auto_start=False)
        else:
            self._refresh_queue_window(select_index=self._selected_queue_index())
            self._refresh_display()

    def _toggle_selected_done(self) -> None:
        idx = self._selected_queue_index()
        if idx is None:
            return
        self.queue[idx].done = not self.queue[idx].done
        self._save_queue()
        self._update_queue_button()
        self._refresh_queue_window(select_index=idx)

    def _reset_done_flags(self) -> None:
        for it in self.queue:
            it.done = False
        self._save_queue()
        self._update_queue_button()
        self._refresh_queue_window(select_index=self._selected_queue_index())

    def _import_queue_file(self) -> None:
        path_str = filedialog.askopenfilename(
            parent=self._queue_window,
            title="Upload Speaker Queue (CSV or TXT)",
            filetypes=[
                ("CSV / TXT files", "*.csv *.txt"),
                ("CSV files", "*.csv"),
                ("Text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        if not path_str:
            return
        try:
            items = parse_queue_file(
                Path(path_str),
                default_talk=self.talk_var.get().strip() or "15",
                default_talk_warn=self.talk_warn_var.get().strip() or "2",
                default_qa=self.qa_var.get().strip() or "5",
                default_qa_warn=self.qa_warn_var.get().strip() or "1",
                default_buffer=self.buffer_var.get().strip() or "1",
            )
        except OSError as exc:
            messagebox.showerror("Upload Failed", str(exc), parent=self._queue_window)
            return

        if not items:
            messagebox.showwarning(
                "Upload Queue",
                "No valid speakers found in the file.",
                parent=self._queue_window,
            )
            return

        self.queue = items
        self.queue_index = -1
        self._save_queue()
        self._update_queue_button()
        self._refresh_queue_window()
        if self.phase in (Phase.READY, Phase.DONE):
            self._load_speaker(0, auto_start=False)
        messagebox.showinfo("Queue Loaded", f"Loaded {len(items)} speaker(s).", parent=self._queue_window)

    def _export_queue_template(self) -> None:
        path_str = filedialog.asksaveasfilename(
            parent=self._queue_window,
            title="Save Speaker Queue Template CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile="speaker_queue_template.csv",
        )
        if not path_str:
            return
        try:
            with open(path_str, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["speaker", "talk_min", "talk_warn_min", "qa_min", "qa_warn_min", "buffer_min", "link"])
                writer.writerow(["Kim Minsoo - Opening Keynote", "20", "5", "10", "2", "2", "https://example.com/keynote"])
                writer.writerow(["Park Jisoo - Session 1", "15", "2", "5", "1", "1", ""])
                writer.writerow(["Lee Hannah - Lightning Talk", "5", "1", "2", "0.5", "0.5", ""])
            messagebox.showinfo("Template Saved", "Template CSV created.", parent=self._queue_window)
        except OSError as exc:
            messagebox.showerror("Save Failed", str(exc), parent=self._queue_window)

    def _online_speakers(self) -> frozenset[int]:
        now = time.monotonic()
        with self._web_lock:
            stale = [k for k, ts in self._web_clients.items() if now - ts > 4.5]
            for k in stale:
                del self._web_clients[k]
            return frozenset(self._web_clients.keys())

    def _refresh_queue_window(self, select_index: int | None = None) -> None:
        tree = self._queue_tree
        if tree is None or not tree.winfo_exists():
            return
        online = self._online_speakers()
        self._web_last_online_set = online
        tree.delete(*tree.get_children())
        for idx, item in enumerate(self.queue):
            is_online = (idx + 1) in online
            dot = "● " if is_online else ""
            if idx == self.queue_index:
                state_str = f"{dot}▶ RUN"
                tags: tuple[str, ...] = ("active_row",)
            elif item.done:
                state_str = f"{dot}✓ Done"
                tags = ("done_row",)
            elif is_online:
                state_str = "● Ready"
                tags = ("online_row",)
            else:
                state_str = ""
                tags = ()
            tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    f"{idx + 1:02d}",
                    state_str,
                    item.title,
                    item.talk_min,
                    item.talk_warn_min,
                    item.qa_min,
                    item.qa_warn_min,
                    item.buffer_min,
                    item.link,
                    "✕",
                ),
                tags=tags,
            )
        target = select_index if select_index is not None else (self.queue_index if 0 <= self.queue_index < len(self.queue) else None)
        if target is not None and 0 <= target < len(self.queue):
            tree.selection_set(str(target))
            tree.see(str(target))

    def _on_queue_click(self, event: tk.Event) -> str | None:
        tree = self._queue_tree
        if tree is None or not tree.winfo_exists():
            return None
        region = tree.identify("region", event.x, event.y)
        if region != "cell":
            return None
        col_id = tree.identify_column(event.x)
        if not col_id:
            return None
        if tree.column(col_id, "id") == "del":
            row_id = tree.identify_row(event.y)
            if row_id:
                try:
                    self._remove_queue_index(int(row_id))
                except ValueError:
                    pass
                return "break"
        return None

    def _on_queue_double_click(self, event: tk.Event) -> None:
        tree = self._queue_tree
        if tree is None or not tree.winfo_exists():
            return
        col_id = tree.identify_column(event.x)
        if col_id and tree.column(col_id, "id") == "del":
            return
        self._jump_to_selected_speaker()

    def _selected_queue_index(self) -> int | None:
        tree = self._queue_tree
        if tree is None or not tree.winfo_exists():
            return None
        sel = tree.selection()
        if not sel or not self.queue:
            return None
        try:
            idx = int(sel[0])
        except ValueError:
            return None
        return idx if 0 <= idx < len(self.queue) else None

    def _jump_to_selected_speaker(self) -> None:
        idx = self._selected_queue_index()
        if idx is None:
            return
        self._load_speaker(idx, auto_start=False)

    def _move_queue_item(self, direction: int) -> None:
        idx = self._selected_queue_index()
        if idx is None:
            return
        new_idx = idx + direction
        if not (0 <= new_idx < len(self.queue)):
            return
        self.queue[idx], self.queue[new_idx] = self.queue[new_idx], self.queue[idx]
        if self.queue_index == idx:
            self.queue_index = new_idx
        elif self.queue_index == new_idx:
            self.queue_index = idx
        self._save_queue()
        self._refresh_queue_window(select_index=new_idx)
        self._refresh_display()

    def _remove_queue_index(self, idx: int) -> None:
        if not (0 <= idx < len(self.queue)):
            return
        del self.queue[idx]
        if not self.queue:
            self.queue_index = -1
        elif idx < self.queue_index:
            self.queue_index -= 1
        elif self.queue_index >= len(self.queue):
            self.queue_index = len(self.queue) - 1
        self._save_queue()
        self._update_queue_button()
        self._refresh_queue_window(select_index=min(idx, len(self.queue) - 1) if self.queue else None)
        self._update_active_link_button()
        self._refresh_display()

    def _remove_queue_item(self) -> None:
        idx = self._selected_queue_index()
        if idx is None:
            return
        self._remove_queue_index(idx)

    def _clear_queue(self) -> None:
        if not self.queue:
            return
        parent = self._queue_window if (self._queue_window is not None and self._queue_window.winfo_exists()) else self.root
        if not messagebox.askyesno(
            "Clear Queue",
            f"Delete all {len(self.queue)} speaker(s) from the queue?",
            parent=parent,
        ):
            return
        self.queue.clear()
        self.queue_index = -1
        self.title_var.set("")
        self._save_queue()
        self._update_queue_button()
        self._update_active_link_button()
        self._refresh_queue_window()
        self._refresh_display()
        self._update_web_state()

    # -----------------------------------------------------------------------
    # Session History & Log Window
    # -----------------------------------------------------------------------
    def _record_session(self) -> None:
        title = self.title_var.get().strip() or "(Untitled)"
        record = SessionRecord(
            finished_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            title=title,
            talk_planned=self.talk_duration,
            talk_elapsed=self.talk_elapsed_final,
            qa_planned=self.qa_duration,
            qa_elapsed=self.qa_elapsed_final,
        )
        self.history.append(record)
        self._refresh_log_window()

    def open_log_window(self) -> None:
        if self._log_window is not None and self._log_window.winfo_exists():
            self._log_window.attributes("-topmost", self.always_on_top)
            self._log_window.lift()
            self._log_window.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title("Session Log")
        win.configure(bg=BG_MAIN)
        win.geometry("900x480")
        win.minsize(680, 340)
        # Keep Session Log above the main window even when Pin Top is enabled
        win.transient(self.root)
        if self.always_on_top:
            win.attributes("-topmost", True)
        self._log_window = win

        tk.Label(
            win,
            text="Completed Sessions",
            font=(UI_FONT, 16, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
        ).pack(anchor="w", padx=18, pady=(16, 10))

        list_frame = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        list_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        listbox = tk.Listbox(
            list_frame,
            font=(MONO_FONT, 13),
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            selectbackground=COLOR_ACCENT,
            selectforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            activestyle="none",
            yscrollcommand=scrollbar.set,
        )
        listbox.pack(fill="both", expand=True, padx=12, pady=10)
        scrollbar.configure(command=listbox.yview)
        self._log_listbox = listbox

        btn_row = tk.Frame(win, bg=BG_MAIN)
        btn_row.pack(fill="x", padx=18, pady=(0, 16))

        for text, cmd, bg, hover, side, pad in [
            ("Export CSV", self._export_log_csv, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER, "left", (0, 8)),
            ("Clear Log", self._clear_log, COLOR_BTN_DANGER, COLOR_BTN_DANGER_HOVER, "left", (0, 0)),
            ("Close", win.destroy, COLOR_BTN, COLOR_BTN_HOVER, "right", (0, 0)),
        ]:
            b = tk.Button(
                btn_row,
                text=text,
                command=cmd,
                font=(UI_FONT, 12, "bold"),
                bg=bg,
                fg=TEXT_PRIMARY,
                activebackground=hover,
                activeforeground=TEXT_PRIMARY,
                relief="flat",
                bd=0,
                padx=16,
                pady=8,
                cursor="hand2",
            )
            self._attach_hover(b, bg, hover)
            b.pack(side=side, padx=pad)

        self._refresh_log_window()
        win.lift()
        win.focus_force()

    def _refresh_log_window(self) -> None:
        if self._log_listbox is None or not self._log_listbox.winfo_exists():
            return
        self._log_listbox.delete(0, tk.END)
        if not self.history:
            self._log_listbox.insert(tk.END, "  (No completed sessions yet)")
            return
        for idx, rec in enumerate(self.history, start=1):
            line = f"{idx:02d}. [{rec.finished_at[11:]}] {rec.title:<22} | {rec.summary_line()}"
            self._log_listbox.insert(tk.END, line)

    def _export_log_csv(self) -> None:
        if not self.history:
            messagebox.showinfo("Session Log", "No completed sessions to export.", parent=self._log_window)
            return
        path = filedialog.asksaveasfilename(
            parent=self._log_window,
            title="Export Session Log",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=f"conference_timer_log_{datetime.now().strftime('%Y%m%d')}.csv",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "finished_at",
                    "title",
                    "talk_planned_sec",
                    "talk_elapsed_sec",
                    "qa_planned_sec",
                    "qa_elapsed_sec",
                ])
                for rec in self.history:
                    writer.writerow([
                        rec.finished_at,
                        rec.title,
                        rec.talk_planned,
                        rec.talk_elapsed,
                        rec.qa_planned,
                        rec.qa_elapsed,
                    ])
            messagebox.showinfo("Export Complete", f"Saved {len(self.history)} session(s).", parent=self._log_window)
        except OSError as exc:
            messagebox.showerror("Export Failed", str(exc), parent=self._log_window)

    def _clear_log(self) -> None:
        self.history.clear()
        self._refresh_log_window()

    # -----------------------------------------------------------------------
    # Live Speaker Message (moderator -> speaker stage banner)
    # -----------------------------------------------------------------------
    def focus_message_entry(self) -> None:
        if self.chrome_hidden:
            self.toggle_chrome_visibility()
        if self.msg_entry is not None:
            self.msg_entry.focus_set()
            self.msg_entry.selection_range(0, "end")

    def send_speaker_message(self, text: str | None = None) -> None:
        msg = (self.msg_var.get() if text is None else text).strip()
        if not msg:
            self.clear_speaker_message()
            return
        self.speaker_message = msg
        self.msg_var.set(msg)

        if self._msg_clear_job is not None:
            self.root.after_cancel(self._msg_clear_job)
            self._msg_clear_job = None
        if self.msg_auto_clear_var.get():
            self._msg_clear_job = self.root.after(15000, self.clear_speaker_message)

        self._apply_speaker_message_banners()
        if self.msg_flash_var.get():
            self._start_msg_blink()
        else:
            self._stop_msg_blink()
        # Return focus to main window so shortcuts (P/N/R/Space/Enter) work immediately
        self.root.focus_set()

    def clear_speaker_message(self) -> None:
        self.speaker_message = ""
        self.msg_var.set("")
        if self._msg_clear_job is not None:
            self.root.after_cancel(self._msg_clear_job)
            self._msg_clear_job = None
        self._stop_msg_blink()
        self._apply_speaker_message_banners()
        self.root.focus_set()

    def _apply_speaker_message_banners(self, bg_override: str | None = None) -> None:
        msg = self.speaker_message
        bg = bg_override or COLOR_MSG_BG
        # Main moderator window banner
        if self.main_msg_banner is not None and self.main_msg_banner.winfo_exists():
            if msg:
                self.main_msg_banner.configure(text=msg, bg=bg, fg=BG_MAIN)
                if not self.main_msg_banner.winfo_ismapped():
                    self.main_msg_banner.pack(before=self.timer_canvas, fill="x", padx=28, pady=(6, 2))
            else:
                if self.main_msg_banner.winfo_ismapped():
                    self.main_msg_banner.pack_forget()
        # Separate Stage Display banner
        if self._stage_msg_banner is not None and self._stage_msg_banner.winfo_exists():
            if msg and self._stage_timer_canvas is not None:
                self._stage_msg_banner.configure(text=msg, bg=bg, fg=BG_MAIN)
                if not self._stage_msg_banner.winfo_ismapped():
                    self._stage_msg_banner.pack(
                        before=self._stage_timer_canvas, fill="x", padx=48, pady=(10, 4)
                    )
            else:
                if self._stage_msg_banner.winfo_ismapped():
                    self._stage_msg_banner.pack_forget()
        self._schedule_resize_update()
        self._schedule_stage_resize()
        self._sync_mini_timer()
        self._update_web_state()

    def _start_msg_blink(self) -> None:
        if self._msg_blink_job is not None:
            return
        self._msg_blink_step()

    def _msg_blink_step(self) -> None:
        self._msg_blink_job = None
        if not self.speaker_message or not self.msg_flash_var.get():
            self._msg_blink_state = False
            self._apply_speaker_message_banners(COLOR_MSG_BG)
            return
        self._msg_blink_state = not self._msg_blink_state
        bg = COLOR_MSG_BG if self._msg_blink_state else COLOR_MSG_BG_ALT
        self._apply_speaker_message_banners(bg)
        self._msg_blink_job = self.root.after(450, self._msg_blink_step)

    def _stop_msg_blink(self) -> None:
        if self._msg_blink_job is not None:
            self.root.after_cancel(self._msg_blink_job)
            self._msg_blink_job = None
        self._msg_blink_state = False

    # -----------------------------------------------------------------------
    # Dual-Monitor Stage Display (clean speaker-only projector window)
    # -----------------------------------------------------------------------
    def toggle_stage_display(self) -> None:
        if self._stage_window is not None and self._stage_window.winfo_exists():
            self.close_stage_display()
        else:
            self.open_stage_display()

    def open_stage_display(self) -> None:
        if self._stage_window is not None and self._stage_window.winfo_exists():
            self._stage_window.lift()
            return

        win = tk.Toplevel(self.root)
        win.title(f"{APP_TITLE} — Stage Display")
        win.configure(bg=BG_MAIN)
        win.minsize(300, 140)
        win.protocol("WM_DELETE_WINDOW", self.close_stage_display)
        self._stage_window = win
        self._stage_fullscreen = False
        self._stage_size_mode: str = "full" if len(get_monitors()) >= 2 else "half"
        self._stage_size_btns: dict[str, tk.Label] = {}
        self._stage_font = tkfont.Font(family=self._display_font_family, size=200, weight="bold")
        self._stage_last_fit_key = (0, 0, "")

        # Detect secondary monitor on Windows and auto-place fullscreen there
        monitors = get_monitors()
        if len(monitors) >= 2:
            mx, my, mw, mh, _is_primary = monitors[1]
            win.geometry(f"{mw}x{mh}+{mx}+{my}")
            win.update_idletasks()
            self._stage_fullscreen = True
            win.attributes("-fullscreen", True)
        else:
            win.geometry("1024x600")

        frame = tk.Frame(win, bg=BG_MAIN, highlightbackground=BG_MAIN, highlightthickness=4)
        frame.pack(fill="both", expand=True)
        self._stage_frame = frame

        # Dedicated slim top bar so size presets NEVER overlap the phase badge or title
        top_bar = tk.Frame(frame, bg=BG_MAIN)
        top_bar.pack(side="top", fill="x", padx=8, pady=(4, 0))
        self._stage_top_bar = top_bar
        self._stage_compact = False

        # One-click size preset toolbar (top-right inside top_bar)
        sz_bar = tk.Frame(top_bar, bg=BG_MAIN)
        sz_bar.pack(side="right", anchor="ne")
        self._stage_size_btns = {}
        for mode_key, mode_lbl in (("corner", "Corner"), ("quarter", "¼"), ("half", "Half"), ("full", "Full")):
            btn = tk.Label(
                sz_bar,
                text=mode_lbl,
                font=(UI_FONT, 8, "bold"),
                fg=TEXT_SECONDARY,
                bg="#1A1A1A",
                cursor="hand2",
                padx=7,
                pady=2,
            )
            btn.pack(side="left", padx=(4, 0))
            btn.bind("<Button-1>", lambda _e, m=mode_key: self._apply_stage_size(m))
            self._stage_size_btns[mode_key] = btn
        self._refresh_stage_size_buttons()

        center = tk.Frame(frame, bg=BG_MAIN)
        center.pack(side="top", fill="both", expand=True, padx=10, pady=(0, 4))
        self._stage_center = center

        self._stage_title_label = tk.Label(
            center, text="", font=(UI_FONT, 24, "bold"), fg=TEXT_SECONDARY, bg=BG_MAIN
        )

        badge_col = tk.Frame(center, bg=BG_MAIN)
        badge_col.pack(fill="x", pady=(4, 0))
        self._stage_badge_col = badge_col

        self._stage_phase_badge = tk.Label(
            badge_col, text="READY", font=(UI_FONT, 26, "bold"), fg=BG_MAIN, bg=COLOR_READY, padx=32, pady=4
        )
        self._stage_phase_badge.pack(side="top")

        status_slot = tk.Frame(badge_col, bg=BG_MAIN, height=48)
        status_slot.pack(side="top", fill="x", pady=(6, 0))
        status_slot.pack_propagate(False)
        self._stage_status_slot = status_slot

        self._stage_status_badge = tk.Label(
            status_slot, text="", font=(UI_FONT, 16, "bold"), fg=BG_MAIN, bg=COLOR_WARN, padx=22, pady=3
        )

        self._stage_msg_banner = tk.Label(
            center,
            text="",
            font=(UI_FONT, 26, "bold"),
            fg=BG_MAIN,
            bg=COLOR_MSG_BG,
            padx=32,
            pady=10,
            wraplength=1400,
        )

        bottom_block = tk.Frame(center, bg=BG_MAIN)
        bottom_block.pack(side="bottom", fill="x", pady=(0, 8))
        self._stage_bottom_block = bottom_block

        meta_row = tk.Frame(bottom_block, bg=BG_MAIN)
        meta_row.pack(fill="x", padx=20, pady=(0, 6))
        self._stage_meta_row = meta_row

        self._stage_meta_label = tk.Label(
            meta_row, text="", font=(UI_FONT, 16), fg=TEXT_SECONDARY, bg=BG_MAIN
        )
        self._stage_meta_label.pack(side="left")

        self._stage_end_label = tk.Label(
            meta_row, text="", font=(UI_FONT, 16), fg=TEXT_SECONDARY, bg=BG_MAIN
        )
        self._stage_end_label.pack(side="right")

        self._stage_progress_canvas = tk.Canvas(
            bottom_block, height=38, bg=BG_MAIN, highlightthickness=0, bd=0
        )
        self._stage_progress_canvas.pack(fill="x", padx=20, pady=(0, 6))
        self._stage_progress_canvas.bind("<Configure>", lambda _e: self._draw_progress_bar())

        self._stage_summary_label = tk.Label(
            bottom_block, text="", font=(UI_FONT, 18), fg=TEXT_MUTED, bg=BG_MAIN
        )
        self._stage_summary_label.pack(pady=(0, 2))

        self._stage_timer_canvas = tk.Canvas(center, bg=BG_MAIN, highlightthickness=0, bd=0)
        self._stage_timer_canvas.pack(expand=True, fill="both")
        self._stage_timer_canvas.bind("<Configure>", lambda _e: self._schedule_stage_resize())
        self._stage_timer_canvas.bind("<Double-Button-1>", lambda _e: self._toggle_stage_fullscreen())

        win.bind("<Key-f>", lambda _e: self._toggle_stage_fullscreen())
        win.bind("<Key-F>", lambda _e: self._toggle_stage_fullscreen())
        win.bind("<F11>", lambda _e: self._toggle_stage_fullscreen())
        win.bind("<Escape>", lambda _e: self._exit_stage_fullscreen())
        win.bind("<Configure>", lambda _e: self._schedule_stage_resize())

        self._update_toggle_buttons()
        self._apply_speaker_message_banners()
        self._sync_stage_display()
        self._schedule_stage_resize()

    def _toggle_stage_fullscreen(self) -> None:
        if self._stage_window is None or not self._stage_window.winfo_exists():
            return
        self._stage_fullscreen = not self._stage_fullscreen
        self._stage_window.attributes("-fullscreen", self._stage_fullscreen)
        self._schedule_stage_resize()

    def _exit_stage_fullscreen(self) -> None:
        if self._stage_window is None or not self._stage_window.winfo_exists():
            return
        if self._stage_fullscreen:
            self._stage_fullscreen = False
            self._stage_window.attributes("-fullscreen", False)
            self._schedule_stage_resize()

    def _schedule_stage_resize(self) -> None:
        if self._stage_window is None or not self._stage_window.winfo_exists():
            return
        if self._stage_resize_job is not None:
            self.root.after_cancel(self._stage_resize_job)
        self._stage_resize_job = self.root.after(40, self._apply_stage_resize)

    def _refresh_stage_size_buttons(self) -> None:
        for k, btn in getattr(self, "_stage_size_btns", {}).items():
            if btn.winfo_exists():
                active = (k == getattr(self, "_stage_size_mode", ""))
                btn.configure(bg=COLOR_READY if active else "#1A1A1A", fg=BG_MAIN if active else TEXT_SECONDARY)

    def _apply_stage_size(self, mode: str) -> None:
        win = self._stage_window
        if win is None or not win.winfo_exists():
            return
        self._stage_size_mode = mode
        monitors = get_monitors()
        if monitors:
            mx, my, mw, mh, _ = monitors[1] if (len(monitors) >= 2 and mode == "full") else monitors[0]
        else:
            mx, my = 0, 0
            mw, mh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()

        if mode == "full":
            win.geometry(f"{mw}x{mh}+{mx}+{my}")
            self._stage_fullscreen = True
            win.attributes("-fullscreen", True)
        else:
            self._stage_fullscreen = False
            win.attributes("-fullscreen", False)
            if mode == "corner":
                w, h = 360, 185
                x, y = mx + mw - w - 20, my + mh - h - 56
            elif mode == "quarter":
                w, h = max(480, mw // 2 - 24), max(260, mh // 2 - 48)
                x, y = mx + mw - w - 16, my + mh - h - 56
            else:  # half
                w, h = max(680, int(mw * 0.72)), max(420, int(mh * 0.72))
                x, y = mx + (mw - w) // 2, my + (mh - h) // 2
            win.geometry(f"{w}x{h}+{x}+{y}")
        self._refresh_stage_size_buttons()
        self._schedule_stage_resize()

    def _apply_stage_resize(self) -> None:
        self._stage_resize_job = None
        if self._stage_window is None or not self._stage_window.winfo_exists():
            return
        w = max(300, self._stage_window.winfo_width())
        h = max(140, self._stage_window.winfo_height())
        scale = min(w / 1220.0, h / 720.0)
        scale = max(0.30, min(2.0, scale))
        compact = (getattr(self, "_stage_size_mode", "") == "corner") or (h < 240)
        self._stage_compact = compact
        compact_badge = getattr(self, "_stage_compact_phase_badge", None)
        top_bar = getattr(self, "_stage_top_bar", None)
        badge_col = getattr(self, "_stage_badge_col", None)
        meta_row = getattr(self, "_stage_meta_row", None)
        bottom_block = getattr(self, "_stage_bottom_block", None)
        center = getattr(self, "_stage_center", None)

        if self._stage_title_label is not None:
            if compact:
                if self._stage_title_label.winfo_ismapped():
                    self._stage_title_label.pack_forget()
            else:
                self._stage_title_label.configure(font=(UI_FONT, max(9, int(22 * scale)), "bold"))
        if self._stage_phase_badge is not None:
            self._stage_phase_badge.configure(
                font=(UI_FONT, max(9, int(24 * scale)), "bold"),
                padx=max(10, int(32 * scale)),
                pady=max(1, int(4 * scale)),
            )
            if compact:
                # Hide center badge_col in compact mode; show compact badge inside top_bar instead
                if self._stage_phase_badge.winfo_ismapped():
                    self._stage_phase_badge.pack_forget()
                if compact_badge is None and top_bar is not None:
                    compact_badge = tk.Label(
                        top_bar,
                        text=self.phase_badge.cget("text"),
                        font=(UI_FONT, 8, "bold"),
                        fg=self.phase_badge.cget("fg"),
                        bg=self.phase_badge.cget("bg"),
                        padx=8,
                        pady=2,
                    )
                    self._stage_compact_phase_badge = compact_badge
                if compact_badge is not None:
                    compact_badge.configure(
                        text=self.phase_badge.cget("text"),
                        bg=self.phase_badge.cget("bg"),
                        fg=self.phase_badge.cget("fg"),
                    )
                    if not compact_badge.winfo_ismapped():
                        compact_badge.pack(side="left", anchor="nw")
                if badge_col is not None and badge_col.winfo_ismapped():
                    badge_col.pack_forget()
            else:
                if compact_badge is not None and compact_badge.winfo_ismapped():
                    compact_badge.pack_forget()
                if badge_col is not None and not badge_col.winfo_ismapped():
                    before_w = self._stage_timer_canvas if (self._stage_timer_canvas is not None and self._stage_timer_canvas.winfo_ismapped()) else None
                    if before_w is not None:
                        badge_col.pack(fill="x", pady=(4, 0), before=before_w)
                    else:
                        badge_col.pack(fill="x", pady=(4, 0))
                if not self._stage_phase_badge.winfo_ismapped():
                    if self._stage_status_slot is not None and self._stage_status_slot.winfo_ismapped():
                        self._stage_phase_badge.pack(side="top", before=self._stage_status_slot)
                    else:
                        self._stage_phase_badge.pack(side="top")
                if (
                    self._stage_title_label is not None
                    and self.title_var.get().strip()
                    and badge_col is not None
                    and badge_col.winfo_ismapped()
                    and not self._stage_title_label.winfo_ismapped()
                ):
                    self._stage_title_label.pack(before=badge_col, pady=(4, 2))
        if self._stage_status_badge is not None:
            self._stage_status_badge.configure(
                font=(UI_FONT, max(8, int(16 * scale)), "bold"),
                padx=max(8, int(22 * scale)),
                pady=max(1, int(3 * scale)),
            )
        if self._stage_status_slot is not None:
            status_visible = bool(self._stage_status_badge is not None and self._stage_status_badge.winfo_ismapped())
            if compact or not status_visible:
                if self._stage_status_slot.winfo_ismapped():
                    self._stage_status_slot.pack_forget()
            else:
                if not self._stage_status_slot.winfo_ismapped():
                    self._stage_status_slot.pack(side="top", fill="x", pady=(4, 0))
                self._stage_status_slot.configure(height=max(18, int(40 * scale)))
        if self._stage_msg_banner is not None:
            self._stage_msg_banner.configure(
                font=(UI_FONT, max(9, int(24 * scale)), "bold"),
                padx=max(10, int(32 * scale)),
                pady=max(3, int(10 * scale)),
                wraplength=max(240, int(w * 0.88)),
            )
        if meta_row is not None:
            if compact:
                if meta_row.winfo_ismapped():
                    meta_row.pack_forget()
            else:
                if not meta_row.winfo_ismapped() and self._stage_progress_canvas is not None:
                    meta_row.pack(fill="x", padx=20, pady=(0, 6), before=self._stage_progress_canvas)
        if self._stage_meta_label is not None and not compact:
            self._stage_meta_label.configure(font=(UI_FONT, max(9, int(15 * scale))))
        if self._stage_end_label is not None and not compact:
            self._stage_end_label.configure(font=(UI_FONT, max(9, int(15 * scale))))
        if self._stage_summary_label is not None:
            if compact:
                if self._stage_summary_label.winfo_ismapped():
                    self._stage_summary_label.pack_forget()
            else:
                if not self._stage_summary_label.winfo_ismapped():
                    self._stage_summary_label.pack(pady=(0, 2))
                self._stage_summary_label.configure(font=(UI_FONT, max(9, int(17 * scale))))
        if bottom_block is not None:
            bottom_block.pack_configure(pady=(0, 4 if compact else 8))
        if self._stage_progress_canvas is not None:
            self._stage_progress_canvas.configure(height=max(8, int(30 * scale)))
            self._stage_progress_canvas.pack_configure(padx=6 if compact else 14, pady=(2 if compact else 0, 2 if compact else 4))
        if center is not None:
            center.pack_configure(padx=2 if compact else 4, pady=(0, 2 if compact else 2))

        if self._stage_timer_canvas is not None and self._stage_font is not None:
            self._stage_last_fit_key = self._render_clock_on_canvas(
                self._stage_timer_canvas,
                self._stage_font,
                self._stage_last_fit_key,
                self._timer_text_value,
                self._timer_text_color,
                force=True,
            )

    def _sync_stage_display(self) -> None:
        if self._stage_window is None or not self._stage_window.winfo_exists():
            return
        # Mirror title banner (hidden in compact Corner mode)
        title = self.title_var.get().strip()
        if self._stage_title_label is not None and self._stage_badge_col is not None:
            if title and not getattr(self, "_stage_compact", False) and self._stage_badge_col.winfo_ismapped():
                self._stage_title_label.configure(text=title)
                if not self._stage_title_label.winfo_ismapped():
                    self._stage_title_label.pack(before=self._stage_badge_col, pady=(4, 2))
            else:
                if self._stage_title_label.winfo_ismapped():
                    self._stage_title_label.pack_forget()
        # Mirror phase badge (and compact top-bar badge)
        if self._stage_phase_badge is not None:
            self._stage_phase_badge.configure(
                text=self.phase_badge.cget("text"),
                bg=self.phase_badge.cget("bg"),
                fg=self.phase_badge.cget("fg"),
            )
        compact_badge = getattr(self, "_stage_compact_phase_badge", None)
        if compact_badge is not None and compact_badge.winfo_exists():
            compact_badge.configure(
                text=self.phase_badge.cget("text"),
                bg=self.phase_badge.cget("bg"),
                fg=self.phase_badge.cget("fg"),
            )
        # Mirror 6 o'clock status badge (collapse status_slot when empty so digits fill more space)
        if self._stage_status_badge is not None:
            status_text = self.status_badge.cget("text")
            if status_text and self.status_badge.winfo_ismapped() and not getattr(self, "_stage_compact", False):
                if self._stage_status_slot is not None and not self._stage_status_slot.winfo_ismapped():
                    self._stage_status_slot.pack(side="top", fill="x", pady=(4, 0))
                self._stage_status_badge.configure(
                    text=status_text,
                    bg=self.status_badge.cget("bg"),
                    fg=self.status_badge.cget("fg"),
                )
                if not self._stage_status_badge.winfo_ismapped():
                    self._stage_status_badge.pack(anchor="center", expand=True)
            else:
                if self._stage_status_badge.winfo_ismapped():
                    self._stage_status_badge.pack_forget()
                if self._stage_status_slot is not None and self._stage_status_slot.winfo_ismapped():
                    self._stage_status_slot.pack_forget()
        # Mirror stage border highlight
        if self._stage_frame is not None:
            self._stage_frame.configure(highlightbackground=self.stage.cget("highlightbackground"))
        # Mirror meta / end / summary (clean speaker-friendly text)
        if self._stage_meta_label is not None:
            self._stage_meta_label.configure(text=self.elapsed_meta_label.cget("text"))
        if self._stage_end_label is not None:
            self._stage_end_label.configure(text=self.end_time_label.cget("text"))
        if self._stage_summary_label is not None:
            # Strip moderator-only key hints from the speaker stage view
            raw_sum = str(self.summary_label.cget("text"))
            self._stage_summary_label.configure(
                text=_strip_moderator_hints(raw_sum),
                fg=self.summary_label.cget("fg"),
            )
        # Mirror giant clock digits
        if self._stage_timer_canvas is not None and self._stage_font is not None:
            self._stage_last_fit_key = self._render_clock_on_canvas(
                self._stage_timer_canvas,
                self._stage_font,
                self._stage_last_fit_key,
                self._timer_text_value,
                self._timer_text_color,
            )

    def close_stage_display(self) -> None:
        if self._stage_resize_job is not None:
            self.root.after_cancel(self._stage_resize_job)
            self._stage_resize_job = None
        if self._stage_window is not None and self._stage_window.winfo_exists():
            self._stage_window.destroy()
        self._stage_window = None
        self._stage_fullscreen = False
        self._stage_frame = None
        self._stage_top_bar = None
        self._stage_center = None
        self._stage_compact = False
        self._stage_compact_phase_badge = None
        self._stage_bottom_block = None
        self._stage_meta_row = None
        self._stage_title_label = None
        self._stage_badge_col = None
        self._stage_phase_badge = None
        self._stage_status_slot = None
        self._stage_status_badge = None
        self._stage_msg_banner = None
        self._stage_timer_canvas = None
        self._stage_progress_canvas = None
        self._stage_meta_label = None
        self._stage_end_label = None
        self._stage_summary_label = None
        self._stage_font = None
        self._update_toggle_buttons()

    # -----------------------------------------------------------------------
    # Settings / Guide / About Dialog (top-bar ⚙ Settings or Ctrl+,)
    # -----------------------------------------------------------------------
    def open_settings_window(self, initial_tab: int = 0) -> None:
        if self._settings_window is not None and self._settings_window.winfo_exists():
            if self._settings_notebook is not None:
                try:
                    self._settings_notebook.select(initial_tab)
                except tk.TclError:
                    pass
            self._settings_window.lift()
            self._settings_window.focus_force()
            self._refresh_settings_monitor_info()
            return

        win = tk.Toplevel(self.root)
        win.title(f"Settings — {APP_TITLE}")
        win.configure(bg=BG_MAIN)
        win.geometry("700x790")
        win.minsize(640, 775)
        win.transient(self.root)
        if self.always_on_top:
            win.attributes("-topmost", True)
        self._settings_window = win

        # Dark ttk.Notebook style
        style = ttk.Style(win)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Settings.TNotebook", background=BG_MAIN, borderwidth=0)
        style.configure(
            "Settings.TNotebook.Tab",
            background=BG_CARD,
            foreground=TEXT_SECONDARY,
            padding=(16, 8),
            font=(UI_FONT, 10, "bold"),
            borderwidth=0,
        )
        style.map(
            "Settings.TNotebook.Tab",
            background=[("selected", BG_INPUT), ("active", "#262626")],
            foreground=[("selected", TEXT_PRIMARY), ("active", TEXT_PRIMARY)],
        )

        header = tk.Frame(win, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x", padx=12, pady=(12, 8))
        tk.Label(
            header,
            text=f"⚙  Settings  •  {APP_TITLE}",
            font=(UI_FONT, 13, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
        ).pack(side="left", padx=14, pady=10)

        nb = ttk.Notebook(win, style="Settings.TNotebook")
        nb.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self._settings_notebook = nb

        def make_section(parent: tk.Widget, title: str) -> tk.Frame:
            sec = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
            sec.pack(fill="x", padx=12, pady=(10, 0))
            tk.Label(
                sec,
                text=title,
                font=(UI_FONT, 9, "bold"),
                fg=COLOR_READY,
                bg=BG_CARD,
            ).pack(anchor="w", padx=12, pady=(8, 4))
            body = tk.Frame(sec, bg=BG_CARD)
            body.pack(fill="x", padx=12, pady=(0, 10))
            return body

        # --- Tab 1: General ---
        tab_general = tk.Frame(nb, bg=BG_MAIN)
        nb.add(tab_general, text="General")

        audio_body = make_section(tab_general, "AUDIO")
        tk.Checkbutton(
            audio_body,
            text="Enable chime alerts (M)",
            variable=self._settings_sound_var,
            command=self._toggle_sound_from_settings,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(side="left")
        test_btn = self._make_button(audio_body, "Sound Test", self.test_sound, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER)
        test_btn.configure(font=(UI_FONT, 9, "bold"), padx=12, pady=4)
        test_btn.pack(side="right")

        win_body = make_section(tab_general, "WINDOW & STAGE DISPLAY")
        row_win = tk.Frame(win_body, bg=BG_CARD)
        row_win.pack(fill="x")
        tk.Checkbutton(
            row_win,
            text="Always on top / Pin windows (T)",
            variable=self._settings_pin_var,
            command=self._toggle_pin_from_settings,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(side="left")
        clean_btn = self._make_button(row_win, "Clean Mode (H)", self.toggle_chrome_visibility, BG_INPUT, "#334155")
        clean_btn.configure(font=(UI_FONT, 9, "bold"), padx=10, pady=4)
        clean_btn.pack(side="right")

        row_stage = tk.Frame(win_body, bg=BG_CARD)
        row_stage.pack(fill="x", pady=(8, 0))
        self._settings_monitor_label = tk.Label(
            row_stage, text="", font=(UI_FONT, 9), fg=TEXT_MUTED, bg=BG_CARD
        )
        self._settings_monitor_label.pack(side="left")
        stage_btn = self._make_button(
            row_stage, "Open Stage Display (D)", self.toggle_stage_display, COLOR_BTN, COLOR_BTN_HOVER
        )
        stage_btn.configure(font=(UI_FONT, 9, "bold"), padx=10, pady=4)
        stage_btn.pack(side="right")
        self._settings_stage_btn = stage_btn

        row_mini = tk.Frame(win_body, bg=BG_CARD)
        row_mini.pack(fill="x", pady=(8, 0))
        tk.Label(
            row_mini,
            text="Zoom-style floating pill (always on top, draggable)",
            font=(UI_FONT, 9),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(side="left")
        mini_btn = self._make_button(
            row_mini, "Open Mini Timer (I)", self.toggle_mini_timer, COLOR_BTN, COLOR_BTN_HOVER
        )
        mini_btn.configure(font=(UI_FONT, 9, "bold"), padx=10, pady=4)
        mini_btn.pack(side="right")
        self._settings_mini_btn = mini_btn

        web_body = make_section(tab_general, "WEB MIRROR (LAN / PHONE / ZOOM)")
        web_top = tk.Frame(web_body, bg=BG_CARD)
        web_top.pack(fill="x")
        tk.Checkbutton(
            web_top,
            text=f"Enable Web Mirror server (port {WEB_MIRROR_PORT})",
            variable=self._web_mirror_var,
            command=self.toggle_web_mirror,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(side="left")
        open_web_btn = self._make_button(web_top, "Open Browser", self.open_mirror_in_browser, BG_INPUT, "#334155")
        open_web_btn.configure(font=(UI_FONT, 9, "bold"), padx=9, pady=3)
        open_web_btn.pack(side="right")
        copy_web_btn = self._make_button(web_top, "Copy URL", self.copy_mirror_url, BG_INPUT, "#334155")
        copy_web_btn.configure(font=(UI_FONT, 9, "bold"), padx=9, pady=3)
        copy_web_btn.pack(side="right", padx=(0, 5))

        self._web_url_label = tk.Label(
            web_body,
            text="Stopped (LAN mirroring off by default)",
            font=(MONO_FONT, 9),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        )
        self._web_url_label.pack(anchor="w", pady=(6, 0))

        cf_row = tk.Frame(web_body, bg=BG_CARD)
        cf_row.pack(fill="x", pady=(8, 0))
        self._cf_btn = self._make_button(
            cf_row, "Cloudflare Tunnel", self.toggle_cloudflare_tunnel, COLOR_BTN, COLOR_BTN_HOVER
        )
        self._cf_btn.configure(font=(UI_FONT, 9, "bold"), padx=10, pady=3)
        self._cf_btn.pack(side="left", padx=(0, 6))
        self._pg_btn = self._make_button(
            cf_row, "Pinggy (SSH)", self.toggle_pinggy_tunnel, COLOR_BTN, COLOR_BTN_HOVER
        )
        self._pg_btn.configure(font=(UI_FONT, 9, "bold"), padx=10, pady=3)
        self._pg_btn.pack(side="left")
        self._cf_copy_btn = self._make_button(
            cf_row, "Copy Public URL", self.copy_public_url, BG_INPUT, "#334155"
        )
        self._cf_copy_btn.configure(font=(UI_FONT, 9, "bold"), padx=9, pady=3, state="disabled")
        self._cf_copy_btn.pack(side="right")

        self._cf_status_label = tk.Label(
            web_body,
            text="",
            font=(MONO_FONT, 9),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        )
        self._cf_status_label.pack(anchor="w", pady=(4, 0))

        tk.Label(
            web_body,
            text="Named Tunnel (optional — fixed URL, no expiration):",
            font=(UI_FONT, 8, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(anchor="w", pady=(8, 2))
        named_row = tk.Frame(web_body, bg=BG_CARD)
        named_row.pack(fill="x")
        tk.Label(named_row, text="Token:", font=(UI_FONT, 9), fg=TEXT_SECONDARY, bg=BG_CARD).pack(
            side="left", padx=(0, 4)
        )
        tok_entry = tk.Entry(
            named_row,
            textvariable=self._cf_token_var,
            show="•",
            font=(MONO_FONT, 9),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            bd=4,
            width=22,
        )
        tok_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tok_entry.bind("<FocusOut>", lambda _e: self._save_config())
        tk.Label(named_row, text="URL:", font=(UI_FONT, 9), fg=TEXT_SECONDARY, bg=BG_CARD).pack(
            side="left", padx=(0, 4)
        )
        url_entry = tk.Entry(
            named_row,
            textvariable=self._cf_named_url_var,
            font=(MONO_FONT, 9),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            bd=4,
            width=24,
        )
        url_entry.pack(side="left", fill="x", expand=True)
        url_entry.bind("<FocusOut>", lambda _e: self._save_config())
        tk.Label(
            web_body,
            text="Leave blank for free Quick Tunnel. Stored locally in timer_config.json (gitignored).",
            font=(UI_FONT, 8),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(anchor="w", pady=(2, 0))

        queue_body = make_section(tab_general, "QUEUE & SPEAKER MESSAGES")
        tk.Checkbutton(
            queue_body,
            text="Auto-start next speaker when Buffer finishes",
            variable=self.auto_start_var,
            command=self._save_config,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(anchor="w", pady=(0, 4))
        tk.Checkbutton(
            queue_body,
            text="Flash speaker message banner",
            variable=self.msg_flash_var,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(anchor="w", pady=(0, 4))
        tk.Checkbutton(
            queue_body,
            text="Auto-clear speaker message after 15 seconds",
            variable=self.msg_auto_clear_var,
            font=(UI_FONT, 10),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            bd=0,
            highlightthickness=0,
        ).pack(anchor="w")

        # --- Tab 2: Guide ---
        tab_guide = tk.Frame(nb, bg=BG_MAIN)
        nb.add(tab_guide, text="Guide")

        qs_body = make_section(tab_guide, "QUICK START")
        tk.Label(
            qs_body,
            text=(
                "• Single Screen: Set Talk / Q&A minutes (or pick a preset) and press Enter.\n"
                "• Dual Monitor: Click Stage (D) to project a clean speaker-only clock on Monitor 2.\n"
                "• Queue & Buffer: Press Q to build a speaker table (auto-saved to timer_queue.json).\n"
                "• Live Messages: Press S, type a note (or click a quick preset), and press Enter."
            ),
            font=(UI_FONT, 9),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
            justify="left",
            anchor="w",
        ).pack(anchor="w")

        wm_body = make_section(tab_guide, "WEB MIRROR & PUBLIC TUNNELS")
        tk.Label(
            wm_body,
            text=(
                "• Same Wi-Fi: Local mirror starts ON automatically with event-driven SSE sync\n"
                "  (clients count down locally from endsAt with minimal traffic and low latency).\n"
                "• Other networks: Use Cloudflare Tunnel or Pinggy (SSH) in Settings (no signup).\n"
                "  Pinggy uses built-in Windows ssh.exe and skips trycloudflare.com DNS delays.\n"
                "• NXDOMAIN tip: New trycloudflare.com URLs need ~5–15s for DNS propagation."
            ),
            font=(UI_FONT, 9),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
            justify="left",
            anchor="w",
        ).pack(anchor="w")

        sc_body = make_section(tab_guide, "KEYBOARD SHORTCUTS")
        shortcuts = [
            ("Enter / Space", "Start or Pause (Space only outside text inputs)"),
            ("P", "Pause current phase (TALK / Q&A / BUFFER)"),
            ("Any Key", "Resume when paused (ignores action shortcuts)"),
            ("N  /  R", "Next phase  /  Reset current timer"),
            ("=  /  -", "Adjust remaining time by +30s  /  -30s"),
            ("D  /  S", "Toggle Stage Display  /  Focus message input"),
            ("I", "Toggle Zoom-style floating Mini Timer"),
            ("H  /  F", "Hide UI (Clean Mode)  /  Fullscreen toggle"),
            ("Q  /  L", "Open Speaker Queue  /  Session Log"),
            ("M  /  T", "Mute sound  /  Pin window on top"),
            ("Ctrl + ,", "Open Settings / Guide / About"),
            ("Esc", "Exit Clean Mode & Fullscreen (safe — never quits)"),
        ]
        for k, desc in shortcuts:
            row = tk.Frame(sc_body, bg=BG_CARD)
            row.pack(fill="x", pady=1)
            tk.Label(
                row,
                text=k,
                width=14,
                anchor="w",
                font=(MONO_FONT, 9, "bold"),
                fg=COLOR_READY,
                bg=BG_CARD,
            ).pack(side="left")
            tk.Label(
                row,
                text=desc,
                anchor="w",
                font=(UI_FONT, 9),
                fg=TEXT_SECONDARY,
                bg=BG_CARD,
            ).pack(side="left")

        # --- Tab 3: About ---
        tab_about = tk.Frame(nb, bg=BG_MAIN)
        nb.add(tab_about, text="About")

        about_body = make_section(tab_about, "TWOMINLEFT")
        tk.Label(
            about_body,
            text=f"{APP_TITLE}",
            font=(UI_FONT, 16, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
        ).pack(anchor="w", pady=(2, 4))
        tk.Label(
            about_body,
            text=(
                "Offline-first academic conference & presentation timer built with\n"
                "zero external dependencies (Python standard library + tkinter).\n\n"
                "Features: drift-free monotonic timing, TALK / Q&A / BUFFER flow,\n"
                "inline speaker queue editor, dual-monitor Stage Display, and\n"
                "real-time speaker message banners."
            ),
            font=(UI_FONT, 9),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
            justify="left",
        ).pack(anchor="w")

        paths_body = make_section(tab_about, "LOCAL DATA FILES")
        tk.Label(
            paths_body,
            text=f"Folder:  {APP_DIR}\nConfig:  {CONFIG_PATH.name}\nQueue:   {QUEUE_PATH.name}",
            font=(MONO_FONT, 9),
            fg=TEXT_MUTED,
            bg=BG_CARD,
            justify="left",
        ).pack(anchor="w")

        lic_body = make_section(tab_about, "VERSION & LICENSE")
        tk.Label(
            lic_body,
            text=f"Version: {APP_VERSION}   •   License: MIT   •   Build: Standalone Desktop App",
            font=(UI_FONT, 9),
            fg=TEXT_SECONDARY,
            bg=BG_CARD,
        ).pack(anchor="w")

        # Close button footer
        footer = tk.Frame(win, bg=BG_MAIN)
        footer.pack(fill="x", padx=12, pady=(0, 12))
        close_btn = self._make_button(footer, "Close", win.destroy, COLOR_BTN, COLOR_BTN_HOVER)
        close_btn.configure(font=(UI_FONT, 9, "bold"), padx=16, pady=5)
        close_btn.pack(side="right")

        self._refresh_settings_monitor_info()
        self._update_toggle_buttons()
        try:
            nb.select(initial_tab)
        except tk.TclError:
            pass

    def _toggle_sound_from_settings(self) -> None:
        self.sound_enabled = bool(self._settings_sound_var.get())
        self._update_toggle_buttons()
        self._save_config()

    def _toggle_pin_from_settings(self) -> None:
        target = bool(self._settings_pin_var.get())
        if target != self.always_on_top:
            self.toggle_always_on_top()

    def _refresh_settings_monitor_info(self) -> None:
        if self._settings_monitor_label is None or not self._settings_monitor_label.winfo_exists():
            return
        mons = get_monitors()
        if len(mons) >= 2:
            txt = f"{len(mons)} displays detected — auto fullscreen on Monitor 2"
        elif len(mons) == 1:
            txt = "1 display detected — opens as resizable window"
        else:
            txt = "Display detection unavailable — opens as window"
        self._settings_monitor_label.configure(text=txt)

    # -----------------------------------------------------------------------
    # Zoom-style Floating Mini Timer (compact draggable always-on-top pill)
    # -----------------------------------------------------------------------
    def toggle_mini_timer(self) -> None:
        if self._mini_window is not None and self._mini_window.winfo_exists():
            self.close_mini_timer()
        else:
            self.open_mini_timer()

    def open_mini_timer(self) -> None:
        if self._mini_window is not None and self._mini_window.winfo_exists():
            self._mini_window.lift()
            return

        win = tk.Toplevel(self.root)
        win.title(f"{APP_TITLE} — Floating")
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=BG_MAIN)
        self._mini_window = win

        frame = tk.Frame(win, bg="#0A0A0A", highlightbackground=COLOR_READY, highlightthickness=2)
        frame.pack(fill="both", expand=True)
        self._mini_frame = frame

        top_row = tk.Frame(frame, bg="#0A0A0A")
        top_row.pack(fill="x", padx=8, pady=(5, 0))

        phase_lbl = tk.Label(
            top_row,
            text="READY",
            font=(UI_FONT, 9, "bold"),
            fg=BG_MAIN,
            bg=COLOR_READY,
            padx=8,
            pady=1,
        )
        phase_lbl.pack(side="left")
        self._mini_phase_label = phase_lbl

        close_lbl = tk.Label(
            top_row,
            text="×",
            font=(UI_FONT, 12, "bold"),
            fg=TEXT_MUTED,
            bg="#0A0A0A",
            cursor="hand2",
            padx=4,
        )
        close_lbl.pack(side="right")
        close_lbl.bind("<Button-1>", lambda _e: self.close_mini_timer())

        self._mini_size_btns = {}
        for mode_key, mode_lbl in (("full", "Full"), ("quarter", "¼"), ("corner", "Corner")):
            btn = tk.Label(
                top_row,
                text=mode_lbl,
                font=(UI_FONT, 8, "bold"),
                fg=TEXT_SECONDARY,
                bg="#1A1A1A",
                cursor="hand2",
                padx=6,
                pady=1,
            )
            btn.pack(side="right", padx=(0, 3))
            btn.bind("<Button-1>", lambda _e, m=mode_key: self._apply_mini_size(m, reposition=True))
            self._mini_size_btns[mode_key] = btn

        time_lbl = tk.Label(
            frame,
            text=self._timer_text_value,
            font=(self._display_font_family, 32, "bold"),
            fg=TEXT_PRIMARY,
            bg="#0A0A0A",
        )
        time_lbl.pack(expand=True, pady=(0, 2))
        self._mini_time_label = time_lbl

        msg_lbl = tk.Label(
            frame,
            text="",
            font=(UI_FONT, 8, "bold"),
            fg=BG_MAIN,
            bg=COLOR_MSG_BG,
            padx=6,
            pady=2,
            wraplength=268,
        )
        self._mini_msg_label = msg_lbl

        prog = tk.Canvas(frame, height=5, bg=BG_TRACK, highlightthickness=0, bd=0)
        prog.pack(fill="x", side="bottom")
        self._mini_progress_canvas = prog

        # Drag anywhere on the widget to reposition; double-click lifts main window
        def start_drag(event: tk.Event) -> None:
            self._mini_drag_offset = (event.x_root - win.winfo_x(), event.y_root - win.winfo_y())

        def do_drag(event: tk.Event) -> None:
            dx, dy = self._mini_drag_offset
            win.geometry(f"+{event.x_root - dx}+{event.y_root - dy}")

        for w in (frame, top_row, phase_lbl, time_lbl, msg_lbl):
            w.bind("<Button-1>", start_drag)
            w.bind("<B1-Motion>", do_drag)
            w.bind("<Double-Button-1>", lambda _e: self.root.lift())

        self._apply_mini_size(self._mini_size_mode, reposition=True)
        self._update_toggle_buttons()
        self._sync_mini_timer()

    def _apply_mini_size(self, mode: str, reposition: bool = False) -> None:
        self._mini_size_mode = mode if mode in ("corner", "quarter", "full") else "corner"
        win = self._mini_window
        if win is None or not win.winfo_exists():
            return
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        has_msg = bool(self.speaker_message)
        if self._mini_size_mode == "full":
            w, h = sw, sh
            x, y = 0, 0
            time_pt = max(84, min(220, int(h * 0.30)))
            phase_pt, msg_pt, prog_h = 20, 18, 12
        elif self._mini_size_mode == "quarter":
            w = max(460, sw // 2 - 40)
            h = max(230, sh // 2 - 50) + (38 if has_msg else 0)
            x, y = max(12, sw - w - 20), max(12, sh - h - 56)
            time_pt = max(50, min(116, int(h * 0.36)))
            phase_pt, msg_pt, prog_h = 12, 11, 8
        else:
            w = 296
            h = 140 if has_msg else 108
            x, y = max(12, sw - w - 24), 28
            time_pt, phase_pt, msg_pt, prog_h = 32, 9, 8, 5

        if not reposition and self._mini_size_mode != "full":
            x, y = win.winfo_x(), win.winfo_y()
        win.geometry(f"{w}x{h}+{x}+{y}")

        if self._mini_time_label is not None:
            self._mini_time_label.configure(font=(self._display_font_family, time_pt, "bold"))
        if self._mini_phase_label is not None:
            self._mini_phase_label.configure(font=(UI_FONT, phase_pt, "bold"), padx=max(8, phase_pt))
        if self._mini_msg_label is not None:
            self._mini_msg_label.configure(font=(UI_FONT, msg_pt, "bold"), wraplength=max(180, w - 28))
        if self._mini_progress_canvas is not None:
            self._mini_progress_canvas.configure(height=prog_h)
        for k, btn in self._mini_size_btns.items():
            if btn.winfo_exists():
                active = (k == self._mini_size_mode)
                btn.configure(bg=COLOR_READY if active else "#1A1A1A", fg=BG_MAIN if active else TEXT_SECONDARY)

    def close_mini_timer(self) -> None:
        if self._mini_window is not None and self._mini_window.winfo_exists():
            self._mini_window.destroy()
        self._mini_window = None
        self._mini_frame = None
        self._mini_phase_label = None
        self._mini_time_label = None
        self._mini_msg_label = None
        self._mini_progress_canvas = None
        self._update_toggle_buttons()

    def _sync_mini_timer(self) -> None:
        if self._mini_window is None or not self._mini_window.winfo_exists():
            return
        border = self.stage.cget("highlightbackground")
        if border == BG_MAIN:
            border = str(self.phase_badge.cget("bg"))
        if self._mini_frame is not None:
            self._mini_frame.configure(highlightbackground=border)
        if self._mini_phase_label is not None:
            status = str(self.status_badge.cget("text")) if self.status_badge.winfo_ismapped() else ""
            if status:
                self._mini_phase_label.configure(
                    text=status,
                    bg=self.status_badge.cget("bg"),
                    fg=self.status_badge.cget("fg"),
                )
            else:
                self._mini_phase_label.configure(
                    text=self.phase_badge.cget("text"),
                    bg=self.phase_badge.cget("bg"),
                    fg=self.phase_badge.cget("fg"),
                )
        if self._mini_time_label is not None:
            self._mini_time_label.configure(
                text=self._timer_text_value,
                fg=self._timer_text_color,
            )
        if self._mini_msg_label is not None and self._mini_progress_canvas is not None:
            if self.speaker_message:
                self._mini_msg_label.configure(text=self.speaker_message)
                if not self._mini_msg_label.winfo_ismapped():
                    self._mini_msg_label.pack(before=self._mini_progress_canvas, fill="x", padx=6, pady=(0, 3))
            else:
                if self._mini_msg_label.winfo_ismapped():
                    self._mini_msg_label.pack_forget()
            self._apply_mini_size(self._mini_size_mode, reposition=False)
        if self._mini_progress_canvas is not None:
            c = self._mini_progress_canvas
            w = max(10, c.winfo_width())
            h = max(4, int(c.cget("height")))
            c.delete("all")
            fill_w = int(w * max(0.0, min(1.0, self._web_last_ratio)))
            if fill_w > 0:
                c.create_rectangle(0, 0, fill_w, h, fill=self._web_last_bar_color, outline="")

    # -----------------------------------------------------------------------
    # Local LAN Web Mirror Server (stdlib http.server, OFF by default)
    # -----------------------------------------------------------------------
    def _update_web_state(self) -> None:
        raw_sum = str(self.summary_label.cget("text"))
        clean_summary = _strip_moderator_hints(raw_sum)
        status_text = str(self.status_badge.cget("text")) if self.status_badge.winfo_ismapped() else ""
        # Build per-speaker wait estimates for /?speaker=<N> personal mirror links
        queue_payload: list[dict[str, object]] = []
        running_wait = 0.0
        if self.phase == Phase.READY:
            cur_rem = float(self.talk_duration + self.qa_duration + (self.buffer_duration if self._has_next_speaker() else 0))
        elif self.phase == Phase.TALK:
            cur_rem = max(0.0, self.talk_duration - self._current_elapsed()) + self.qa_duration + (self.buffer_duration if self._has_next_speaker() else 0)
        elif self.phase == Phase.QA:
            cur_rem = max(0.0, self.qa_duration - self._current_elapsed()) + (self.buffer_duration if self._has_next_speaker() else 0)
        elif self.phase == Phase.BUFFER:
            cur_rem = max(0.0, self.buffer_duration - self._current_elapsed())
        else:
            cur_rem = 0.0

        online = self._online_speakers()
        for idx, it in enumerate(self.queue):
            if idx == self.queue_index:
                est = 0.0
                running_wait = cur_rem
            elif idx > self.queue_index and not it.done:
                est = running_wait
                running_wait += (
                    parse_minutes_to_seconds(it.talk_min)
                    + parse_minutes_to_seconds(it.qa_min)
                    + parse_minutes_to_seconds(it.buffer_min)
                )
            else:
                est = 0.0
            queue_payload.append({
                "num": idx + 1,
                "title": it.title,
                "done": bool(it.done),
                "est_wait_sec": int(est),
                "talk_min": it.talk_min,
                "qa_min": it.qa_min,
                "online": (idx + 1) in online,
            })

        is_running = bool(self.running and not self.paused and self.phase in (Phase.TALK, Phase.QA, Phase.BUFFER))
        phase_dur = self._current_duration()
        warn_sec = self._current_warning()
        if self.phase == Phase.READY:
            rem_sec = float(self.talk_duration)
        elif self.phase in (Phase.TALK, Phase.QA, Phase.BUFFER):
            rem_sec = float(phase_dur) - self._current_elapsed()
        else:
            rem_sec = 0.0
        server_now_ms = time.time() * 1000.0
        ends_at_ms = (server_now_ms + rem_sec * 1000.0) if is_running else None

        # Semantic signature ignores pure 1-second ticks while running (clients count down locally)
        semantic_sig: tuple[object, ...] = (
            self.phase.value,
            is_running,
            bool(self.paused),
            phase_dur,
            warn_sec,
            self.title_var.get().strip(),
            self.speaker_message,
            bool(self.msg_flash_var.get()),
            self.queue_index,
            len(self.queue),
            tuple((it.title, bool(it.done), it.talk_min, it.qa_min, (idx + 1) in online) for idx, it in enumerate(self.queue)),
            str(self.end_time_label.cget("text")),
            str(self.summary_label.cget("text")),
            int(round(rem_sec)) if not is_running else 0,
            int(round(ends_at_ms / 1000.0)) if ends_at_ms is not None else 0,
        )

        with self._web_lock:
            changed = semantic_sig != self._web_last_sig
            if changed:
                self._web_event_seq += 1
                self._web_last_sig = semantic_sig
            seq = self._web_event_seq
            snapshot = {
                "version": APP_VERSION,
                "seq": seq,
                "server_now": server_now_ms,
                "is_running": is_running,
                "phase_key": self.phase.value,
                "phase_duration": phase_dur,
                "remaining_sec": rem_sec,
                "ends_at_ms": ends_at_ms,
                "warn_sec": warn_sec,
                "title": self.title_var.get().strip(),
                "phase": str(self.phase_badge.cget("text")),
                "phase_bg": str(self.phase_badge.cget("bg")),
                "phase_fg": str(self.phase_badge.cget("fg")),
                "status": status_text,
                "status_bg": str(self.status_badge.cget("bg")),
                "status_fg": str(self.status_badge.cget("fg")),
                "time": self._timer_text_value,
                "time_color": self._timer_text_color,
                "meta": str(self.elapsed_meta_label.cget("text")),
                "end_time": str(self.end_time_label.cget("text")),
                "summary": clean_summary,
                "ratio": self._web_last_ratio,
                "bar_color": self._web_last_bar_color,
                "warn_ratio": self._web_last_warn_ratio,
                "show_half": self._web_last_show_half,
                "border_color": str(self.stage.cget("highlightbackground")),
                "message": self.speaker_message,
                "message_flash": bool(self.msg_flash_var.get()),
                "active_index": self.queue_index + 1 if 0 <= self.queue_index < len(self.queue) else 0,
                "queue": queue_payload,
            }
            self._web_state = snapshot
            if changed:
                self._web_cond.notify_all()

    def toggle_web_mirror(self) -> None:
        if self._web_server is not None:
            self.stop_web_mirror()
        else:
            self.start_web_mirror()

    def start_web_mirror(self, port: int = WEB_MIRROR_PORT) -> bool:
        if self._web_server is not None:
            return True
        self._update_web_state()
        app_ref = self

        class _MirrorHandler(BaseHTTPRequestHandler):
            def _send_cors(self) -> None:
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")

            def do_OPTIONS(self) -> None:  # noqa: N802
                self.send_response(204)
                self._send_cors()
                self.end_headers()

            def do_GET(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                path = parsed.path
                qs = parse_qs(parsed.query)
                spk_raw = qs.get("speaker", [""])[0]
                spk_num = int(spk_raw) if spk_raw.isdigit() and int(spk_raw) > 0 else 0
                if path == "/api/state":
                    if spk_num > 0:
                        with app_ref._web_lock:
                            app_ref._web_clients[spk_num] = time.monotonic()
                    with app_ref._web_lock:
                        payload = dict(app_ref._web_state)
                    payload["server_now"] = time.time() * 1000.0
                    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, no-transform")
                    self.send_header("Pragma", "no-cache")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif path == "/api/events":
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache, no-store, no-transform")
                    self.send_header("Pragma", "no-cache")
                    self.send_header("Connection", "keep-alive")
                    self.send_header("X-Accel-Buffering", "no")
                    self.end_headers()
                    last_seq = -1
                    try:
                        while app_ref._web_server is not None:
                            if spk_num > 0:
                                with app_ref._web_lock:
                                    app_ref._web_clients[spk_num] = time.monotonic()
                            with app_ref._web_cond:
                                if app_ref._web_event_seq == last_seq:
                                    app_ref._web_cond.wait(timeout=2.5)
                                cur_seq = app_ref._web_event_seq
                                payload = dict(app_ref._web_state)
                            if app_ref._web_server is None:
                                break
                            if cur_seq != last_seq:
                                last_seq = cur_seq
                                payload["server_now"] = time.time() * 1000.0
                                chunk = f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
                            else:
                                chunk = b'data: {"type":"keepalive"}\n\n'
                            self.wfile.write(chunk)
                            self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                        return
                elif path in ("/", "/mini", "/index.html"):
                    body = WEB_MIRROR_HTML.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

        try:
            server = ThreadingHTTPServer(("0.0.0.0", port), _MirrorHandler)
        except OSError as exc:
            self._show_notice(f"Web Mirror failed: {exc}", COLOR_URGENT)
            self._update_toggle_buttons()
            return False

        self._web_port = port
        self._web_server = server
        self._web_thread = threading.Thread(target=server.serve_forever, daemon=True)
        self._web_thread.start()
        self._schedule_web_presence_poll()
        self._update_toggle_buttons()
        self._show_notice(f"Web Mirror live at http://{get_local_ip()}:{port}", COLOR_NORMAL)
        return True

    def _schedule_web_presence_poll(self) -> None:
        if self._web_presence_job is not None:
            self.root.after_cancel(self._web_presence_job)
        self._web_presence_job = self.root.after(1000, self._poll_web_presence)

    def _poll_web_presence(self) -> None:
        self._web_presence_job = None
        if self._web_server is None:
            return
        online = self._online_speakers()
        if online != self._web_last_online_set:
            self._update_web_state()
            if self._queue_window is not None and self._queue_window.winfo_exists():
                sel = self._selected_queue_index()
                self._refresh_queue_window(select_index=sel)
        self._schedule_web_presence_poll()

    def stop_web_mirror(self) -> None:
        if self._web_presence_job is not None:
            self.root.after_cancel(self._web_presence_job)
            self._web_presence_job = None
        with self._web_cond:
            self._web_clients.clear()
            self._web_cond.notify_all()
        self._web_last_online_set = frozenset()
        self.stop_cloudflare_tunnel()
        self.stop_pinggy_tunnel()
        server = self._web_server
        self._web_server = None
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        self._web_thread = None
        self._update_toggle_buttons()

    def _find_ssh(self) -> str | None:
        return shutil.which("ssh")

    def toggle_pinggy_tunnel(self) -> None:
        if self._pg_proc is not None and self._pg_proc.poll() is None:
            self.stop_pinggy_tunnel()
        else:
            self.start_pinggy_tunnel()

    def start_pinggy_tunnel(self) -> bool:
        if self._pg_proc is not None and self._pg_proc.poll() is None:
            return True
        ssh_exe = self._find_ssh()
        if not ssh_exe:
            self._show_notice("OpenSSH (ssh) not found on this system", COLOR_WARN)
            self._update_toggle_buttons()
            return False
        if self._web_server is None and not self.start_web_mirror():
            return False
        # Keep a single active public tunnel URL at a time
        self.stop_cloudflare_tunnel()
        self._pg_url = ""
        self._pg_pending_url = None
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.Popen(
                [
                    ssh_exe,
                    "-T",
                    "-o", "StrictHostKeyChecking=no",
                    "-o", "UserKnownHostsFile=NUL",
                    "-o", "ServerAliveInterval=30",
                    "-o", "ExitOnForwardFailure=yes",
                    "-p", "443",
                    f"-R0:127.0.0.1:{self._web_port}",
                    "free.pinggy.io",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
        except OSError as exc:
            self._show_notice(f"Pinggy SSH failed: {exc}", COLOR_URGENT)
            self._update_toggle_buttons()
            return False

        self._pg_proc = proc
        self._update_toggle_buttons()
        self._show_notice("Starting Pinggy SSH tunnel...", COLOR_WARN)

        def _reader() -> None:
            url_re = re.compile(
                r"https://(?!dashboard\.)[a-zA-Z0-9-]+\.(?:[a-zA-Z0-9-]+\.)*(?:pinggy(?:-free)?\.link|free\.pinggy\.net)"
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                m = url_re.search(line)
                if m and not self._pg_url and not self._pg_pending_url:
                    self._pg_pending_url = m.group(0)

        threading.Thread(target=_reader, daemon=True).start()
        self._schedule_pg_poll()
        return True

    def _schedule_pg_poll(self) -> None:
        if self._pg_poll_job is not None:
            self.root.after_cancel(self._pg_poll_job)
        self._pg_poll_job = self.root.after(200, self._poll_pinggy)

    def _poll_pinggy(self) -> None:
        self._pg_poll_job = None
        if self._pg_pending_url:
            url = self._pg_pending_url
            self._pg_pending_url = None
            self._pg_url = url
            self._update_toggle_buttons()
            self._show_notice(f"Pinggy public link ready: {url}", COLOR_READY)
        if self._pg_proc is not None and self._pg_proc.poll() is None:
            self._schedule_pg_poll()
        else:
            self._pg_url = ""
            self._update_toggle_buttons()

    def stop_pinggy_tunnel(self) -> None:
        if self._pg_poll_job is not None:
            self.root.after_cancel(self._pg_poll_job)
            self._pg_poll_job = None
        self._pg_pending_url = None
        self._pg_url = ""
        proc = self._pg_proc
        self._pg_proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    proc.kill()
                except OSError:
                    pass
        self._update_toggle_buttons()

    def _active_public_url(self) -> str:
        if self._pg_url:
            return self._pg_url
        if self._cf_url and self._cf_ready:
            return self._cf_url
        return ""

    def _find_cloudflared(self) -> str | None:
        found = shutil.which("cloudflared")
        if found:
            return found
        local = APP_DIR / ("cloudflared.exe" if sys.platform.startswith("win") else "cloudflared")
        return str(local) if local.exists() else None

    def toggle_public_tunnel(self) -> None:
        if self._pg_proc is not None and self._pg_proc.poll() is None:
            self.stop_pinggy_tunnel()
        else:
            self.toggle_cloudflare_tunnel()

    def _on_online_btn_click(self) -> None:
        if self._active_public_url():
            self.open_qr_popup("online")
        else:
            self._show_online_menu()

    def _show_online_menu(self) -> None:
        """Popup menu for optional phone links across different Wi-Fi / mobile data."""
        cf_running = self._cf_proc is not None and self._cf_proc.poll() is None
        pg_running = self._pg_proc is not None and self._pg_proc.poll() is None
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground=COLOR_BTN_PRIMARY,
            activeforeground=TEXT_PRIMARY,
            bd=1,
            relief="solid",
            font=(UI_FONT, 9),
        )
        if cf_running:
            menu.add_command(
                label="● Stop Public Link (No time limit)",
                command=self.stop_cloudflare_tunnel,
            )
            menu.add_separator()
            menu.add_command(label="Copy Link", command=self._copy_active_mirror_url)
            menu.add_command(label="Show QR Code", command=self.open_qr_popup)
        elif pg_running:
            menu.add_command(
                label="● Stop Quick Link (60 min)",
                command=self.stop_pinggy_tunnel,
            )
            menu.add_separator()
            menu.add_command(label="Copy Link", command=self._copy_active_mirror_url)
            menu.add_command(label="Show QR Code", command=self.open_qr_popup)
        else:
            menu.add_command(
                label="Public Link (No time limit) — Cloudflare",
                command=self.start_cloudflare_tunnel,
            )
            menu.add_command(
                label="Quick Link (60 min) — Pinggy",
                command=self.start_pinggy_tunnel,
            )
        menu.add_separator()
        menu.add_command(label="Link Settings...", command=self.open_settings_window)

        btn = self.mirror_cf_btn
        x = btn.winfo_rootx()
        y = btn.winfo_rooty() - 4
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def toggle_cloudflare_tunnel(self) -> None:
        if self._cf_proc is not None and self._cf_proc.poll() is None:
            self.stop_cloudflare_tunnel()
        else:
            self.start_cloudflare_tunnel()

    def start_cloudflare_tunnel(self) -> bool:
        if self._cf_proc is not None and self._cf_proc.poll() is None:
            return True
        exe = self._find_cloudflared()
        if not exe:
            install_hint = (
                "winget install Cloudflare.cloudflared"
                if sys.platform.startswith("win")
                else "brew install cloudflared"
            )
            self._show_notice(
                f"cloudflared not installed ({install_hint})", COLOR_WARN
            )
            self._update_toggle_buttons()
            open_page = messagebox.askyesno(
                "cloudflared Not Installed",
                "Cloudflare Tunnel requires the free cloudflared helper "
                "(not bundled with TwoMinLeft).\n\n"
                f"Install command:\n{install_hint}\n\n"
                "Or use Pinggy (SSH) instead — no extra install needed.\n\n"
                "Open the official Cloudflare download page now?",
                parent=self.root,
            )
            if open_page:
                webbrowser.open(
                    "https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"
                )
            return False
        if self._web_server is None and not self.start_web_mirror():
            return False

        self.stop_pinggy_tunnel()
        self._cf_url = ""
        self._cf_pending_url = None
        self._cf_verified_url = None
        self._cf_failed_url = None
        self._cf_verifying = False
        self._cf_ready = False
        self._cf_failed = False
        self._cf_verify_gen += 1
        token = self._cf_token_var.get().strip()
        named_url = self._cf_named_url_var.get().strip().rstrip("/")
        if token and named_url and not named_url.startswith(("http://", "https://")):
            named_url = f"https://{named_url}"
        self._save_config()
        cmd = (
            [exe, "tunnel", "--no-autoupdate", "run", "--token", token]
            if token
            else [exe, "tunnel", "--url", f"http://127.0.0.1:{self._web_port}", "--no-autoupdate"]
        )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
        except OSError as exc:
            self._show_notice(f"Cloudflare tunnel failed: {exc}", COLOR_URGENT)
            self._update_toggle_buttons()
            return False

        self._cf_proc = proc
        if token:
            if named_url:
                self._cf_url = named_url
                self._cf_verifying = True
                self._show_notice("Starting Cloudflare Named Tunnel...", COLOR_WARN)
            else:
                self._show_notice("Named Tunnel running — enter Public URL in Settings to copy links", COLOR_WARN)
        self._update_toggle_buttons()

        def _reader() -> None:
            url_re = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")
            assert proc.stdout is not None
            for line in proc.stdout:
                if token:
                    if named_url and "Registered tunnel connection" in line:
                        self._cf_verified_url = named_url
                else:
                    m = url_re.search(line)
                    if m:
                        self._cf_pending_url = m.group(0)

        threading.Thread(target=_reader, daemon=True).start()
        self._schedule_cf_poll()
        return True

    def _schedule_cf_poll(self) -> None:
        if self._cf_poll_job is not None:
            self.root.after_cancel(self._cf_poll_job)
        self._cf_poll_job = self.root.after(200, self._poll_cloudflare)

    def _poll_cloudflare(self) -> None:
        self._cf_poll_job = None
        if self._cf_pending_url:
            url = self._cf_pending_url
            self._cf_pending_url = None
            self._on_cloudflare_url(url)
        if self._cf_verified_url:
            ready_url = self._cf_verified_url
            self._cf_verified_url = None
            if ready_url == self._cf_url:
                self._cf_ready = True
                self._cf_verifying = False
                self._cf_failed = False
                self._update_toggle_buttons()
                self._show_notice(f"Public link ready: {ready_url}", COLOR_READY)
        if self._cf_failed_url:
            bad_url = self._cf_failed_url
            self._cf_failed_url = None
            if bad_url == self._cf_url:
                self._cf_ready = False
                self._cf_verifying = False
                self._cf_failed = True
                self._update_toggle_buttons()
                self._show_notice(
                    "Not working please use SSH instead", COLOR_URGENT
                )
        if self._cf_proc is not None and self._cf_proc.poll() is None:
            self._schedule_cf_poll()
        else:
            self._update_toggle_buttons()

    def _on_cloudflare_url(self, url: str) -> None:
        self._cf_url = url
        self._cf_ready = False
        self._cf_failed = False
        self._cf_failed_url = None
        self._cf_verifying = True
        self._cf_verify_gen += 1
        gen = self._cf_verify_gen
        self._update_toggle_buttons()
        self._show_notice("Cloudflare tunnel created — verifying DNS (~10s)...", COLOR_WARN)

        def _probe_dns() -> None:
            probe_url = f"{url}/api/state"
            for _ in range(20):
                if gen != self._cf_verify_gen:
                    return
                try:
                    with urllib.request.urlopen(probe_url, timeout=3) as resp:
                        if resp.status == 200:
                            if gen == self._cf_verify_gen:
                                self._cf_verified_url = url
                            return
                except (urllib.error.URLError, OSError, TimeoutError):
                    pass
                time.sleep(1.5)
            # Do NOT report a fake green "Online" link when DNS never resolved
            if gen == self._cf_verify_gen:
                self._cf_failed_url = url

        threading.Thread(target=_probe_dns, daemon=True).start()

    def stop_cloudflare_tunnel(self) -> None:
        if self._cf_poll_job is not None:
            self.root.after_cancel(self._cf_poll_job)
            self._cf_poll_job = None
        self._cf_pending_url = None
        self._cf_verified_url = None
        self._cf_failed_url = None
        self._cf_verifying = False
        self._cf_ready = False
        self._cf_failed = False
        self._cf_verify_gen += 1
        proc = self._cf_proc
        self._cf_proc = None
        self._cf_url = ""
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    proc.kill()
                except OSError:
                    pass
        self._update_toggle_buttons()

    def copy_public_url(self) -> None:
        url = self._active_public_url()
        if not url:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self._show_notice(f"Copied: {url}", COLOR_READY)

    def _active_mirror_url(self) -> str:
        pub = self._active_public_url()
        if pub:
            return pub
        if self._web_server is not None:
            return f"http://{get_local_ip()}:{self._web_port}"
        return ""

    def _open_active_mirror_url(self) -> None:
        url = self._active_mirror_url()
        if url:
            webbrowser.open(url)

    def open_qr_popup(self, mode: str = "active") -> None:
        """Display an offline, zero-dependency QR code for Local Wi-Fi or Online link."""
        is_online = False
        if mode == "local":
            if self._web_server is None and not self.start_web_mirror():
                return
            url = f"http://{get_local_ip()}:{self._web_port}"
        elif mode == "online":
            url = self._active_public_url()
            if not url:
                self._show_online_menu()
                return
            is_online = True
        else:
            url = self._active_mirror_url()
            if not url:
                if not self.start_web_mirror():
                    return
                url = self._active_mirror_url()
            is_online = bool(self._active_public_url())
        if not url:
            return
        existing = getattr(self, "_qr_win", None)
        if existing is not None and existing.winfo_exists():
            try:
                existing.destroy()
            except Exception:
                pass
        win = tk.Toplevel(self.root)
        self._qr_win = win
        title_kind = "Online Phone Link" if is_online else "Local Wi-Fi Link"
        win.title(f"{title_kind} — {APP_TITLE}")
        win.configure(bg=BG_MAIN)
        win.resizable(False, False)
        win.transient(self.root)
        win.bind("<Escape>", lambda _e: win.destroy())

        wrap = tk.Frame(win, bg=BG_MAIN, padx=22, pady=18)
        wrap.pack(fill="both", expand=True)

        tk.Label(
            wrap,
            text=title_kind,
            font=(UI_FONT, 13, "bold"),
            fg=COLOR_NORMAL if is_online else TEXT_PRIMARY,
            bg=BG_MAIN,
        ).pack(pady=(0, 4))

        mode_hint = (
            "Scan from any Wi-Fi or mobile data"
            if is_online
            else "Scan on the same Wi-Fi (no internet required)"
        )
        tk.Label(
            wrap,
            text=mode_hint,
            font=(UI_FONT, 9),
            fg=TEXT_SECONDARY,
            bg=BG_MAIN,
        ).pack(pady=(0, 12))

        try:
            matrix = _make_qr_matrix(url)
            sz = len(matrix)
            quiet = 4
            cell = max(5, min(9, 260 // (sz + quiet * 2)))
            canvas_px = (sz + quiet * 2) * cell
            cv = tk.Canvas(wrap, width=canvas_px, height=canvas_px, bg="#FFFFFF", highlightthickness=0, bd=0)
            cv.pack(pady=(0, 12))
            for r, row in enumerate(matrix):
                for c, val in enumerate(row):
                    if val:
                        x0 = (c + quiet) * cell
                        y0 = (r + quiet) * cell
                        cv.create_rectangle(x0, y0, x0 + cell, y0 + cell, fill="#000000", outline="")
        except Exception as exc:
            tk.Label(
                wrap,
                text=f"Could not generate QR:\n{exc}",
                font=(UI_FONT, 9),
                fg=COLOR_URGENT,
                bg=BG_MAIN,
            ).pack(pady=16)

        tk.Label(
            wrap,
            text=url,
            font=(MONO_FONT, 9),
            fg=COLOR_READY,
            bg=BG_MAIN,
            wraplength=320,
        ).pack(pady=(0, 12))

        btns = tk.Frame(wrap, bg=BG_MAIN)
        btns.pack()

        def _copy_this() -> None:
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            copy_b.configure(text="Copied!", bg="#064E3B", fg=COLOR_NORMAL)
            win.after(1400, lambda: copy_b.winfo_exists() and copy_b.configure(text="Copy Link", bg=COLOR_BTN_PRIMARY, fg=TEXT_PRIMARY))
            self._show_notice(f"Copied: {url}", COLOR_READY)

        copy_b = self._make_button(btns, "Copy Link", _copy_this, COLOR_BTN_PRIMARY, COLOR_BTN_PRIMARY_HOVER)
        copy_b.pack(side="left", padx=(0, 6))
        open_b = self._make_button(btns, "Open", lambda: webbrowser.open(url), BG_INPUT, "#334155")
        open_b.pack(side="left", padx=(0, 6))
        if is_online:
            def _stop_online() -> None:
                if self._pg_proc is not None and self._pg_proc.poll() is None:
                    self.stop_pinggy_tunnel()
                else:
                    self.stop_cloudflare_tunnel()
                win.destroy()

            stop_b = self._make_button(btns, "Stop Online", _stop_online, COLOR_BTN_DANGER, COLOR_BTN_DANGER_HOVER)
            stop_b.pack(side="left", padx=(0, 6))
        close_b = self._make_button(btns, "Close", win.destroy, COLOR_BTN, COLOR_BTN_HOVER)
        close_b.pack(side="left")

        win.update_idletasks()
        px = self.root.winfo_x() + (self.root.winfo_width() - win.winfo_width()) // 2
        py = self.root.winfo_y() + (self.root.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(20, px)}+{max(20, py)}")

    def _copy_active_mirror_url(self) -> None:
        url = self._active_mirror_url()
        if not url:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        if hasattr(self, "mirror_copy_btn"):
            self.mirror_copy_btn.configure(text="Copied!", fg=COLOR_NORMAL)
            self.root.after(1500, lambda: self.mirror_copy_btn.configure(text="Copy Link", fg=TEXT_SECONDARY))
        self._show_notice(f"Copied: {url}", COLOR_READY)

    def copy_mirror_url(self) -> None:
        url = f"http://{get_local_ip()}:{self._web_port}"
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self._show_notice(f"Copied: {url}", COLOR_READY)

    def open_mirror_in_browser(self) -> None:
        if self._web_server is None:
            if not self.start_web_mirror():
                return
        webbrowser.open(f"http://127.0.0.1:{self._web_port}")

    # -----------------------------------------------------------------------
    # Shutdown
    # -----------------------------------------------------------------------
    def _on_close(self) -> None:
        self._cancel_jobs()
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
            self._resize_job = None
        if self._notice_job is not None:
            self.root.after_cancel(self._notice_job)
            self._notice_job = None
        if self._msg_clear_job is not None:
            self.root.after_cancel(self._msg_clear_job)
            self._msg_clear_job = None
        self._stop_msg_blink()
        self.close_mini_timer()
        self.stop_web_mirror()
        self.close_stage_display()
        self._save_config()
        self.root.destroy()


# Minimal ISO/IEC 18004 pure-stdlib QR encoder (Byte mode, ECC Level L, V1-V6).
_QR_GF_EXP = [0] * 512
_QR_GF_LOG = [0] * 256
_qr_x = 1
for _qr_i in range(255):
    _QR_GF_EXP[_qr_i] = _qr_x
    _QR_GF_LOG[_qr_x] = _qr_i
    _qr_x <<= 1
    if _qr_x & 0x100:
        _qr_x ^= 0x11D
for _qr_i in range(255, 512):
    _QR_GF_EXP[_qr_i] = _QR_GF_EXP[_qr_i - 255]

_QR_VERSIONS_L = {
    1: (19, 7, 1, []),
    2: (34, 10, 1, [6, 18]),
    3: (55, 15, 1, [6, 22]),
    4: (80, 20, 1, [6, 26]),
    5: (108, 26, 1, [6, 30]),
    6: (136, 18, 2, [6, 34]),
}


def _qr_gf_mul(a: int, b: int) -> int:
    return 0 if (a == 0 or b == 0) else _QR_GF_EXP[_QR_GF_LOG[a] + _QR_GF_LOG[b]]


def _qr_rs_remainder(data: list[int], ec_len: int) -> list[int]:
    gen = [1]
    for i in range(ec_len):
        nxt = [0] * (len(gen) + 1)
        r = _QR_GF_EXP[i]
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _qr_gf_mul(c, r)
        gen = nxt
    rem = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = rem[i]
        if coef != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _qr_gf_mul(gen[j], coef)
    return rem[len(data):]


def _qr_bch_format(data5: int) -> int:
    d = data5 << 10
    for i in range(14, 9, -1):
        if d & (1 << i):
            d ^= 0x537 << (i - 10)
    return ((data5 << 10) | d) ^ 0x5412


def _make_qr_matrix(text: str) -> list[list[int]]:
    raw = text.encode("utf-8")
    ver = next((v for v in range(1, 7) if len(raw) + 2 <= _QR_VERSIONS_L[v][0]), None)
    if ver is None:
        raise ValueError(f"URL too long for offline QR ({len(raw)} bytes, max 134)")
    total_data_cw, ec_per_block, num_blocks, align = _QR_VERSIONS_L[ver]
    bits: list[int] = []

    def push(val: int, n: int) -> None:
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)

    push(0b0100, 4)
    push(len(raw), 8)
    for b in raw:
        push(b, 8)
    push(0, min(4, total_data_cw * 8 - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)
    data_cw = []
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i:i + 8]:
            byte = (byte << 1) | b
        data_cw.append(byte)
    pi = 0
    while len(data_cw) < total_data_cw:
        data_cw.append((0xEC, 0x11)[pi % 2])
        pi += 1

    blk_len = total_data_cw // num_blocks
    data_blocks = [data_cw[i * blk_len:(i + 1) * blk_len] for i in range(num_blocks)]
    ec_blocks = [_qr_rs_remainder(b, ec_per_block) for b in data_blocks]
    codewords: list[int] = []
    for i in range(blk_len):
        for b in data_blocks:
            codewords.append(b[i])
    for i in range(ec_per_block):
        for b in ec_blocks:
            codewords.append(b[i])

    size = 17 + 4 * ver
    grid = [[-1] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: int) -> None:
        grid[r][c] = val
        func[r][c] = True

    for fr, fc in ((0, 0), (0, size - 7), (size - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = fr + dr, fc + dc
                if 0 <= r < size and 0 <= c < size:
                    on = (0 <= dr <= 6 and 0 <= dc <= 6) and (
                        dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_fn(r, c, 1 if on else 0)

    for ar in align:
        for ac in align:
            if not func[ar][ac]:
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        set_fn(ar + dr, ac + dc, 1 if max(abs(dr), abs(dc)) != 1 else 0)

    for i in range(8, size - 8):
        if not func[6][i]:
            set_fn(6, i, 1 if i % 2 == 0 else 0)
        if not func[i][6]:
            set_fn(i, 6, 1 if i % 2 == 0 else 0)

    set_fn(4 * ver + 9, 8, 1)
    for i in range(9):
        if i != 6:
            func[8][i] = True
            func[i][8] = True
    for i in range(size - 8, size):
        func[8][i] = True
        func[i][8] = True

    bit_stream = [(cw >> i) & 1 for cw in codewords for i in range(7, -1, -1)]
    bi = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r][c]:
                    grid[r][c] = bit_stream[bi] if bi < len(bit_stream) else 0
                    bi += 1
        upward = not upward
        col -= 2

    def masked(mask_id: int) -> list[list[int]]:
        m = [row[:] for row in grid]
        for r in range(size):
            for c in range(size):
                if func[r][c]:
                    continue
                if mask_id == 0:
                    inv = (r + c) % 2 == 0
                elif mask_id == 1:
                    inv = r % 2 == 0
                elif mask_id == 2:
                    inv = c % 3 == 0
                elif mask_id == 3:
                    inv = (r + c) % 3 == 0
                elif mask_id == 4:
                    inv = ((r // 2) + (c // 3)) % 2 == 0
                elif mask_id == 5:
                    inv = ((r * c) % 2 + (r * c) % 3) == 0
                elif mask_id == 6:
                    inv = (((r * c) % 2 + (r * c) % 3) % 2) == 0
                else:
                    inv = (((r + c) % 2 + (r * c) % 3) % 2) == 0
                if inv:
                    m[r][c] ^= 1
        fmt = _qr_bch_format((0b01 << 3) | mask_id)
        for i in range(6):
            bit = (fmt >> i) & 1
            m[8][size - 1 - i] = bit
            m[i][8] = bit
        m[7][8] = (fmt >> 6) & 1
        m[8][8] = (fmt >> 7) & 1
        m[8][7] = (fmt >> 8) & 1
        for i in range(6):
            m[8][5 - i] = (fmt >> (9 + i)) & 1
        for i in range(7):
            m[size - 1 - i][8] = (fmt >> (14 - i)) & 1
        m[8][size - 8] = (fmt >> 7) & 1
        m[8][size - 7] = (fmt >> 6) & 1
        return m

    def penalty(m: list[list[int]]) -> int:
        score = 0
        for r in range(size):
            run = 1
            for c in range(1, size):
                if m[r][c] == m[r][c - 1]:
                    run += 1
                    score += 3 if run == 5 else (1 if run > 5 else 0)
                else:
                    run = 1
        for c in range(size):
            run = 1
            for r in range(1, size):
                if m[r][c] == m[r - 1][c]:
                    run += 1
                    score += 3 if run == 5 else (1 if run > 5 else 0)
                else:
                    run = 1
        for r in range(size - 1):
            for c in range(size - 1):
                if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                    score += 3
        pct = sum(sum(row) for row in m) * 100 / (size * size)
        return score + int(abs(pct - 50) // 5) * 10

    return min((masked(i) for i in range(8)), key=penalty)


def main() -> None:
    root = tk.Tk()
    ConferenceTimerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
