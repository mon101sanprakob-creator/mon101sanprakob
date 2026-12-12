import streamlit as st
import streamlit.components.v1 as components
import base64
import os
import re
import json
import ast
import urllib.parse
import requests

st.set_page_config(
    page_title="Ta101อยู่นิ้งๆไม่เจ็บตัว",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    #MainMenu, header, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
        display: none !important;
        visibility: hidden !important;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"] {
        overflow: hidden !important;
        height: 100dvh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
        background: #040612 !important;
    }
    .block-container, [data-testid="stVerticalBlock"], .element-container, .stComponentFrame {
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100% !important;
        width: 100vw !important;
        height: 100dvh !important;
        overflow: hidden !important;
    }
    iframe {
        display: block !important;
        border: none !important;
        width: 100vw !important;
        height: 100dvh !important;
    }
</style>
""", unsafe_allow_html=True)

def get_logo_data_uri(filename="logo1.png"):
    if os.path.exists(filename):
        with open(filename, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/png;base64,{b64}"
    return ""

def parse_python_tracks(code_text, raw_base_url=""):
    tracks = []
    if not code_text:
        return tracks
    try:
        tree = ast.parse(code_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                try:
                    val = ast.literal_eval(node.value)
                    if isinstance(val, list):
                        for item in val:
                            if isinstance(item, dict):
                                title = item.get("title") or item.get("name") or item.get("song") or item.get("label")
                                url = item.get("url") or item.get("src") or item.get("link") or item.get("file") or item.get("path")
                                artist = item.get("artist") or item.get("by") or "หน้าหลัก.py"
                                if url and isinstance(url, str):
                                    tracks.append({"title": str(title or os.path.basename(url)), "artist": str(artist), "url": url})
                            elif isinstance(item, str) and re.search(r'\.(mp3|wav|ogg|m4a|flac)(\?.*)?$', item, re.I):
                                tracks.append({"title": os.path.basename(item.split("?")[0]), "artist": "หน้าหลัก.py", "url": item})
                    elif isinstance(val, dict):
                        for k, v in val.items():
                            if isinstance(v, str) and re.search(r'\.(mp3|wav|ogg|m4a|flac)(\?.*)?$', v, re.I):
                                tracks.append({"title": str(k), "artist": "หน้าหลัก.py", "url": v})
                except Exception:
                    pass
    except Exception:
        pass

    if not tracks:
        patterns = [
            r'["\'](https?://[^"\']+\.(?:mp3|wav|ogg|m4a|flac)(?:\?[^"\']*)?)["\']',
            r'["\']([^"\']+\.(?:mp3|wav|ogg|m4a|flac))["\']'
        ]
        seen = set()
        for pat in patterns:
            for m in re.finditer(pat, code_text, re.I):
                u = m.group(1).strip()
                if u not in seen:
                    seen.add(u)
                    name = urllib.parse.unquote(os.path.basename(u.split("?")[0]))
                    tracks.append({"title": name, "artist": "หน้าหลัก.py", "url": u})

    normalized = []
    for t in tracks:
        u = t["url"]
        if not u.startswith("http") and not u.startswith("data:"):
            if raw_base_url:
                u = urllib.parse.urljoin(raw_base_url, u.lstrip("./"))
        normalized.append({"title": t["title"], "artist": t["artist"], "url": u})
    return normalized

def load_initial_tracks():
    local_file = "หน้าหลัก.py"
    gh_url = st.secrets.get("GITHUB_PY_URL", "") if hasattr(st, "secrets") else ""
    if gh_url:
        raw_url = gh_url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
        try:
            r = requests.get(raw_url, timeout=8)
            if r.status_code == 200:
                base = raw_url.rsplit("/", 1)[0] + "/"
                return parse_python_tracks(r.text, base), raw_url
        except Exception:
            pass
    if os.path.exists(local_file):
        with open(local_file, "r", encoding="utf-8", errors="ignore") as f:
            return parse_python_tracks(f.read()), "Local: หน้าหลัก.py"
    return [], ""

logo_uri = get_logo_data_uri("logo1.png")
initial_tracks, source_info = load_initial_tracks()

logo_json = json.dumps(logo_uri)
tracks_json = json.dumps(initial_tracks, ensure_ascii=False)
source_json = json.dumps(source_info, ensure_ascii=False)

html_code = f"""
<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800;900&family=Prompt:wght@300;400;600;700&display=swap');

  :root {{
    --neon-red: #ff2a5f;
    --neon-blue: #00d9ff;
    --neon-purple: #b026ff;
    --neon-white: #ffffff;
    --neon-gold: #ffd000;
    --deck-glass: rgba(8, 12, 28, 0.28);
    --deck-glass-strong: rgba(8, 12, 28, 0.42);
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-tap-highlight-color: transparent; }}

  html, body {{
    width: 100vw;
    height: 100dvh;
    overflow: hidden;
    background: #040612;
    color: var(--neon-white);
    font-family: 'Prompt', sans-serif;
  }}

  #space-canvas {{
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100dvh;
    z-index: 0;
    pointer-events: none;
  }}

  #logo-backdrop {{
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%) scale(1);
    width: min(62vw, 460px);
    height: min(62vw, 460px);
    z-index: 1;
    pointer-events: none;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0.30;
    filter: drop-shadow(0 0 26px rgba(0, 217, 255, 0.55)) drop-shadow(0 0 40px rgba(255, 42, 95, 0.35));
  }}

  #logo-backdrop img, #logo-backdrop svg {{
    width: 100%;
    height: 100%;
    object-fit: contain;
    border-radius: 50%;
  }}

  .screen-root {{
    position: relative;
    z-index: 2;
    width: 100vw;
    height: 100dvh;
    padding: 10px 12px;
    display: grid;
    grid-template-rows: auto 1fr auto;
    gap: 8px;
    overflow: hidden;
  }}

  .top-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 12px;
    border-radius: 16px;
    background: var(--deck-glass);
    backdrop-filter: blur(4px);
    border: 1px solid rgba(0, 217, 255, 0.45);
    box-shadow: 0 0 18px rgba(176, 38, 255, 0.25);
    min-width: 0;
  }}

  .title-group {{
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    flex: 1;
  }}

  .mini-logo-slot {{
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: 2px solid var(--neon-gold);
    box-shadow: 0 0 12px var(--neon-gold), 0 0 18px var(--neon-purple);
    overflow: hidden;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(0, 0, 0, 0.35);
  }}

  .mini-logo-slot img, .mini-logo-slot svg {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}

  .app-title {{
    font-size: clamp(0.84rem, 2.2vw, 1.25rem);
    font-weight: 700;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    background: linear-gradient(90deg, #ffffff 0%, #00d9ff 28%, #b026ff 55%, #ff2a5f 78%, #ffd000 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 10px rgba(0, 217, 255, 0.5));
  }}

  .topic-nav {{
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    scrollbar-width: none;
    max-width: 62vw;
    padding-bottom: 1px;
  }}
  .topic-nav::-webkit-scrollbar {{ display: none; }}

  .topic-btn {{
    flex-shrink: 0;
    padding: 6px 11px;
    border-radius: 11px;
    border: 1px solid rgba(255, 255, 255, 0.28);
    background: rgba(12, 18, 42, 0.42);
    color: var(--neon-white);
    font-family: 'Prompt', sans-serif;
    font-size: 0.76rem;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.22s ease, border-color 0.22s ease;
  }}

  .topic-btn:hover {{
    transform: translateY(-2px) scale(1.04);
    border-color: var(--neon-blue);
    box-shadow: 0 0 12px rgba(0, 217, 255, 0.55);
  }}

  .topic-btn.active {{
    transform: scale(1.05);
    border-color: var(--neon-gold);
    background: linear-gradient(135deg, rgba(255, 42, 95, 0.42), rgba(176, 38, 255, 0.45), rgba(0, 217, 255, 0.42));
    box-shadow: 0 0 14px rgba(255, 208, 0, 0.6);
  }}

  .fs-btn {{
    border-color: var(--neon-gold) !important;
    color: var(--neon-gold) !important;
    background: rgba(255, 208, 0, 0.14) !important;
  }}

  .center-stage {{
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 0;
    display: grid;
    grid-template-columns: 168px 1fr;
    gap: 10px;
    align-items: center;
    overflow: hidden;
  }}

  @media (max-width: 720px) {{
    .center-stage {{
      grid-template-columns: 1fr;
      grid-template-rows: auto 1fr;
      gap: 8px;
    }}
    .deck-logo-card {{
      flex-direction: row !important;
      height: 62px !important;
      max-height: 62px !important;
      width: 100% !important;
      padding: 6px 12px !important;
      justify-content: flex-start !important;
      gap: 12px !important;
    }}
    .deck-logo-ring {{
      width: 46px !important;
      height: 46px !important;
      padding: 2.5px !important;
    }}
    .topic-nav {{ max-width: 56vw; }}
  }}

  .deck-logo-card {{
    height: 84%;
    max-height: 280px;
    border-radius: 18px;
    background: var(--deck-glass);
    backdrop-filter: blur(3px);
    border: 1.5px solid rgba(255, 208, 0, 0.55);
    box-shadow: 0 0 20px rgba(0, 217, 255, 0.25), inset 0 0 14px rgba(176, 38, 255, 0.2);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 10px;
  }}

  .deck-logo-ring {{
    width: 98px;
    height: 98px;
    border-radius: 50%;
    padding: 3.5px;
    background: linear-gradient(135deg, var(--neon-red), var(--neon-purple), var(--neon-blue), var(--neon-gold));
    box-shadow: 0 0 20px rgba(0, 217, 255, 0.65), 0 0 28px rgba(255, 42, 95, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.08s linear;
    flex-shrink: 0;
  }}

  .deck-logo-inner {{
    width: 100%;
    height: 100%;
    border-radius: 50%;
    background: rgba(6, 9, 24, 0.55);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .deck-logo-inner img, .deck-logo-inner svg {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}

  .deck-logo-label {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.7rem;
    letter-spacing: 1px;
    color: var(--neon-gold);
    text-shadow: 0 0 8px rgba(255, 208, 0, 0.75);
  }}

  .spectrum-panel {{
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 0;
    border-radius: 18px;
    background: rgba(4, 7, 18, 0.16);
    backdrop-filter: blur(1px);
    border: 1px solid rgba(0, 217, 255, 0.42);
    box-shadow: 0 0 22px rgba(176, 38, 255, 0.22), inset 0 0 18px rgba(0, 217, 255, 0.08);
    overflow: hidden;
  }}

  #spectrum-canvas {{
    width: 100%;
    height: 100%;
    display: block;
  }}

  .viz-switch-floating {{
    position: absolute;
    top: 8px;
    right: 8px;
    display: flex;
    gap: 5px;
    z-index: 3;
    flex-wrap: wrap;
    justify-content: flex-end;
  }}

  .mini-chip {{
    padding: 4px 9px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.3);
    background: rgba(10, 14, 36, 0.45);
    backdrop-filter: blur(4px);
    color: var(--neon-white);
    font-size: 0.7rem;
    cursor: pointer;
    transition: 0.18s;
  }}

  .mini-chip.active, .mini-chip:hover {{
    border-color: var(--neon-red);
    box-shadow: 0 0 12px rgba(255, 42, 95, 0.65);
    color: var(--neon-gold);
  }}

  .pop-drawer {{
    position: fixed;
    left: 50%;
    bottom: 84px;
    transform: translate(-50%, 24px) scale(0.86);
    width: min(94vw, 720px);
    max-height: 56dvh;
    z-index: 20;
    opacity: 0;
    pointer-events: none;
    border-radius: 20px;
    background: var(--deck-glass-strong);
    backdrop-filter: blur(10px);
    border: 1.5px solid var(--neon-purple);
    box-shadow: 0 0 32px rgba(176, 38, 255, 0.5), 0 0 48px rgba(0, 217, 255, 0.3);
    padding: 14px 16px;
    overflow-y: auto;
    transition: transform 0.32s cubic-bezier(0.22, 1.38, 0.36, 1), opacity 0.2s ease;
  }}

  .pop-drawer.open {{
    transform: translate(-50%, 0) scale(1);
    opacity: 1;
    pointer-events: auto;
  }}

  .drawer-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 8px;
    margin-bottom: 10px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.18);
  }}

  .drawer-title {{
    font-weight: 700;
    font-size: 0.94rem;
    background: linear-gradient(90deg, var(--neon-blue), var(--neon-gold), var(--neon-red));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}

  .close-drawer-btn {{
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 1px solid var(--neon-red);
    background: rgba(255, 42, 95, 0.28);
    color: #fff;
    font-weight: 700;
    cursor: pointer;
  }}

    .dsp-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
  }}

  @media (max-width: 600px) {{
    .dsp-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}

  .dsp-box {{
    background: rgba(14, 20, 46, 0.45);
    border: 1px solid rgba(0, 217, 255, 0.35);
    border-radius: 12px;
    padding: 7px 9px;
    text-align: center;
  }}

  .dsp-label {{ font-size: 0.72rem; color: #e2e8f0; }}
  .dsp-val {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.76rem;
    color: var(--neon-gold);
    margin: 2px 0 5px;
  }}

  input[type="range"] {{
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 5px;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--neon-blue), var(--neon-purple), var(--neon-red));
    outline: none;
    cursor: pointer;
  }}

  input[type="range"]::-webkit-slider-thumb {{
    -webkit-appearance: none;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: var(--neon-white);
    border: 2px solid var(--neon-gold);
    box-shadow: 0 0 10px var(--neon-gold);
    cursor: pointer;
  }}

  .fx-actions {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 10px;
  }}

  .mega-btn {{
    padding: 5px 11px;
    border-radius: 9px;
    border: 1px solid var(--neon-red);
    background: rgba(255, 42, 95, 0.28);
    color: #fff;
    font-size: 0.74rem;
    font-weight: 700;
    cursor: pointer;
  }}

  .mega-btn.on {{
    background: linear-gradient(90deg, var(--neon-red), var(--neon-purple));
    box-shadow: 0 0 14px var(--neon-red);
  }}

  .gh-row {{
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
  }}

  .gh-input {{
    flex: 1;
    padding: 7px 11px;
    border-radius: 10px;
    border: 1px solid var(--neon-blue);
    background: rgba(6, 10, 26, 0.55);
    color: #fff;
    font-size: 0.8rem;
    font-family: 'Prompt', sans-serif;
  }}

  .neon-action-btn {{
    padding: 7px 13px;
    border-radius: 10px;
    border: 1px solid var(--neon-gold);
    background: linear-gradient(135deg, rgba(176, 38, 255, 0.7), rgba(0, 217, 255, 0.7));
    color: #fff;
    font-size: 0.78rem;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
  }}

  .playlist-list {{
    display: flex;
    flex-direction: column;
    gap: 6px;
    max-height: 200px;
    overflow-y: auto;
  }}

  .track-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 7px 11px;
    border-radius: 10px;
    background: rgba(16, 22, 52, 0.42);
    border: 1px solid rgba(255, 255, 255, 0.16);
    cursor: pointer;
    transition: 0.16s;
  }}

  .track-row:hover, .track-row.active {{
    border-color: var(--neon-blue);
    background: rgba(0, 217, 255, 0.22);
    box-shadow: 0 0 12px rgba(0, 217, 255, 0.25);
  }}

  .dock-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 7px 12px;
    border-radius: 16px;
    background: var(--deck-glass);
    backdrop-filter: blur(4px);
    border: 1px solid rgba(176, 38, 255, 0.52);
    box-shadow: 0 0 20px rgba(0, 217, 255, 0.25);
    min-width: 0;
  }}

  .now-info {{
    min-width: 82px;
    max-width: 170px;
    overflow: hidden;
    flex-shrink: 1;
  }}

  .now-title {{
    font-size: 0.8rem;
    font-weight: 700;
    color: var(--neon-white);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .now-sub {{
    font-size: 0.68rem;
    color: var(--neon-blue);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .transport-center {{
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 3px;
    max-width: 440px;
    min-width: 120px;
  }}

  .ctrl-btns {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
  }}

  .round-btn {{
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: 1px solid var(--neon-blue);
    background: rgba(12, 18, 44, 0.55);
    color: #fff;
    font-size: 0.9rem;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
    flex-shrink: 0;
  }}

  .round-btn:hover {{
    transform: scale(1.08);
    box-shadow: 0 0 12px var(--neon-blue);
  }}

  .play-main-btn {{
    width: 40px;
    height: 40px;
    border: 2px solid var(--neon-gold);
    background: linear-gradient(135deg, rgba(255, 42, 95, 0.85), rgba(176, 38, 255, 0.85), rgba(0, 217, 255, 0.85));
    font-size: 1.05rem;
    box-shadow: 0 0 14px rgba(255, 42, 95, 0.6);
  }}

  .seek-line {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-family: 'Orbitron', sans-serif;
    font-size: 0.65rem;
    color: #e2e8f0;
  }}

  .vol-box {{
    display: flex;
    align-items: center;
    gap: 5px;
    width: 84px;
    font-size: 0.68rem;
    color: var(--neon-gold);
    flex-shrink: 0;
  }}
</style>
</head>
<body>

<canvas id="space-canvas"></canvas>
<div id="logo-backdrop"></div>

<div class="screen-root" id="screen-root">
  <div class="top-header">
    <div class="title-group">
      <div class="mini-logo-slot" id="header-logo-slot"></div>
      <div class="app-title">Ta101อยู่นิ้งๆไม่เจ็บตัว</div>
    </div>

    <div class="topic-nav">
      <button class="topic-btn" id="tab-playlist" onclick="toggleDrawer('playlist')">🎵 เพลย์ลิสต์</button>
      <button class="topic-btn" id="tab-dsp" onclick="toggleDrawer('dsp')">🎛️ เอฟเฟกต์เสียง</button>
      <button class="topic-btn" id="tab-logo" onclick="toggleDrawer('logo')">🪐 โลโก้ & สี</button>
      <button class="topic-btn fs-btn" id="btn-fullscreen" onclick="toggleFullscreen()">⛶ เต็มจอ</button>
    </div>
  </div>

  <div class="center-stage">
    <div class="deck-logo-card">
      <div class="deck-logo-ring" id="deck-logo-ring">
        <div class="deck-logo-inner" id="deck-logo-inner"></div>
      </div>
      <div class="deck-logo-label">LOGO1.PNG DECK</div>
    </div>

    <div class="spectrum-panel">
      <div class="viz-switch-floating">
        <button class="mini-chip active" onclick="setVizMode('bars', this)">แท่งต่างระดับ</button>
        <button class="mini-chip" onclick="setVizMode('mirror', this)">คลื่นสมมาตร</button>
        <button class="mini-chip" onclick="setVizMode('wave', this)">เส้นนีออน</button>
      </div>
      <canvas id="spectrum-canvas"></canvas>
    </div>
  </div>

  <div class="dock-bar">
    <div class="now-info">
      <div class="now-title" id="current-title">Cosmic Synth Demo</div>
      <div class="now-sub" id="current-artist">กด Play เพื่อเริ่มจังหวะ</div>
    </div>

    <div class="transport-center">
      <div class="ctrl-btns">
        <button class="round-btn" onclick="prevTrack()">⏮</button>
        <button class="round-btn play-main-btn" id="btn-play-pause" onclick="togglePlay()">▶</button>
        <button class="round-btn" onclick="nextTrack()">⏭</button>
      </div>
      <div class="seek-line">
        <span id="time-cur">00:00</span>
        <input type="range" id="seek-bar" min="0" max="100" value="0" step="0.1">
        <span id="time-dur">00:00</span>
      </div>
    </div>

    <div class="vol-box">
      <span>VOL</span>
      <input type="range" id="master-vol" min="0" max="1.2" step="0.02" value="0.85">
    </div>
  </div>
</div>

<div class="pop-drawer" id="drawer-playlist">
  <div class="drawer-head">
    <div class="drawer-title">🎵 เพลย์ลิสต์ & ดึงเพลงจาก หน้าหลัก.py</div>
    <button class="close-drawer-btn" onclick="closeDrawer()">✕</button>
  </div>
  <div class="gh-row">
    <input type="text" id="gh-url-input" class="gh-input" placeholder="วางลิงก์ GitHub ไฟล์ หน้าหลัก.py...">
    <button class="neon-action-btn" onclick="fetchFromGithubUrl()">ดึงเพลง</button>
  </div>
  <div style="display:flex; gap:8px; margin-bottom:10px; flex-wrap:wrap;">
    <label class="mini-chip" style="padding:6px 12px;">
      + เลือกไฟล์เพลงจากเครื่อง
      <input type="file" id="local-audio-input" accept="audio/*" multiple style="display:none;">
    </label>
    <button class="mini-chip" style="padding:6px 12px;" onclick="loadBuiltInSynth()">+ เพลงอวกาศทดสอบ</button>
    <span id="source-badge" style="font-size:0.75rem; color:var(--neon-gold); align-self:center;">พร้อมใช้งาน</span>
  </div>
  <div class="playlist-list" id="playlist-container"></div>
</div>

<div class="pop-drawer" id="drawer-dsp">
  <div class="drawer-head">
    <div class="drawer-title">🎛️ เอฟเฟกต์เครื่องเสียง & อีควอไลเซอร์</div>
    <button class="close-drawer-btn" onclick="closeDrawer()">✕</button>
  </div>
  <div class="dsp-grid">
    <div class="dsp-box">
      <div class="dsp-label">BASS (120Hz)</div>
      <div class="dsp-val" id="val-bass">0 dB</div>
      <input type="range" id="eq-bass" min="-12" max="15" step="1" value="0">
    </div>
    <div class="dsp-box">
      <div class="dsp-label">MID (1kHz)</div>
      <div class="dsp-val" id="val-mid">0 dB</div>
      <input type="range" id="eq-mid" min="-12" max="15" step="1" value="0">
    </div>
    <div class="dsp-box">
      <div class="dsp-label">TREBLE (6.5kHz)</div>
      <div class="dsp-val" id="val-treble">0 dB</div>
      <input type="range" id="eq-treble" min="-12" max="15" step="1" value="0">
    </div>
    <div class="dsp-box">
      <div class="dsp-label">ECHO / DELAY</div>
      <div class="dsp-val" id="val-echo">0%</div>
      <input type="range" id="fx-echo" min="0" max="0.65" step="0.02" value="0">
    </div>
    <div class="dsp-box">
      <div class="dsp-label">SPACE REVERB</div>
      <div class="dsp-val" id="val-reverb">15%</div>
      <input type="range" id="fx-reverb" min="0" max="0.85" step="0.02" value="0.15">
    </div>
    <div class="dsp-box">
      <div class="dsp-label">SPEED / PITCH</div>
      <div class="dsp-val" id="val-speed">1.00x</div>
      <input type="range" id="fx-speed" min="0.7" max="1.35" step="0.05" value="1.0">
    </div>
  </div>
  <div class="fx-actions">
    <button class="mega-btn" id="btn-mega-bass" onclick="toggleMegaBass()">🔥 MEGA BASS: OFF</button>
    <button class="mini-chip" onclick="applyPreset('flat')">Flat</button>
    <button class="mini-chip" onclick="applyPreset('club')">Club Bass</button>
    <button class="mini-chip" onclick="applyPreset('space')">Deep Space</button>
    <button class="mini-chip" onclick="applyPreset('nightcore')">Nightcore</button>
  </div>
</div>

<div class="pop-drawer" id="drawer-logo">
  <div class="drawer-head">
    <div class="drawer-title">🪐 ตั้งค่าโลโก้ logo1.png & พื้นหลังอวกาศ</div>
    <button class="close-drawer-btn" onclick="closeDrawer()">✕</button>
  </div>
  <div style="display:flex; flex-direction:column; gap:12px;">
    <div style="display:flex; align-items:center; gap:12px;">
      <span style="font-size:0.84rem; min-width:130px;">ความโปร่งแสงฉากหลัง:</span>
      <input type="range" id="logo-opacity" min="0.05" max="0.85" step="0.02" value="0.30">
    </div>
    <div>
      <label class="mini-chip" style="padding:7px 14px;">
        อัปโหลดเปลี่ยนไฟล์โลโก้ใหม่
        <input type="file" id="logo-file-input" accept="image/*" style="display:none;">
      </label>
    </div>
  </div>
</div>

<audio id="audio-el" crossorigin="anonymous"></audio>

<script>
  const INITIAL_LOGO = {logo_json};
  const INITIAL_TRACKS = {tracks_json};
  const SOURCE_INFO = {source_json};

  const logoBackdrop = document.getElementById('logo-backdrop');
  const deckLogoInner = document.getElementById('deck-logo-inner');
  const headerLogoSlot = document.getElementById('header-logo-slot');
  const deckLogoRing = document.getElementById('deck-logo-ring');

  function fallbackSvgLogo() {{
    return `
      <svg viewBox="0 0 200 200" width="100%" height="100%">
        <defs>
          <radialGradient id="taGrad" cx="35%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#ffd000"/>
            <stop offset="45%" stop-color="#ff2a5f"/>
            <stop offset="80%" stop-color="#b026ff"/>
            <stop offset="100%" stop-color="#00d9ff"/>
          </radialGradient>
        </defs>
        <circle cx="100" cy="100" r="78" fill="url(#taGrad)"/>
        <text x="100" y="108" text-anchor="middle" fill="#ffffff" font-family="Orbitron, sans-serif" font-weight="900" font-size="24">TA101</text>
      </svg>`;
  }}

  function applyLogoSource(src) {{
    const content = src ? `<img src="${{src}}" alt="logo1.png" />` : fallbackSvgLogo();
    logoBackdrop.innerHTML = content;
    deckLogoInner.innerHTML = content;
    headerLogoSlot.innerHTML = content;
  }}
  applyLogoSource(INITIAL_LOGO);

  document.getElementById('logo-opacity').addEventListener('input', (e) => {{
    logoBackdrop.style.opacity = e.target.value;
  }});

  document.getElementById('logo-file-input').addEventListener('change', (e) => {{
    const file = e.target.files[0];
    if (file) {{
      const reader = new FileReader();
      reader.onload = (ev) => applyLogoSource(ev.target.result);
      reader.readAsDataURL(file);
    }}
  }});

  // ปุ่มขยายเต็มจอ (รองรับทั้งระดับ iframe และหน้าต่างเบราว์เซอร์)
  let pseudoFullscreen = false;
  function toggleFullscreen() {{
    const btn = document.getElementById('btn-fullscreen');
    const doc = window.top ? window.top.document : document;
    const targetEl = window.top ? window.top.document.documentElement : document.documentElement;

    if (!doc.fullscreenElement && !doc.webkitFullscreenElement && !pseudoFullscreen) {{
      const req = targetEl.requestFullscreen || targetEl.webkitRequestFullscreen || document.documentElement.requestFullscreen;
      if (req) {{
        Promise.resolve(req.call(targetEl)).catch(() => {{
          pseudoFullscreen = true;
          btn.textContent = '↙ ย่อจอ';
        }});
      }} else {{
        pseudoFullscreen = true;
        btn.textContent = '↙ ย่อจอ';
      }}
      btn.textContent = '↙ ย่อจอ';
    }} else {{
      const exitFn = doc.exitFullscreen || doc.webkitExitFullscreen || document.exitFullscreen;
      if (exitFn && (doc.fullscreenElement || doc.webkitFullscreenElement)) {{
        Promise.resolve(exitFn.call(doc)).catch(() => {{}});
      }}
      pseudoFullscreen = false;
      btn.textContent = '⛶ เต็มจอ';
    }}
  }}

  // เมนูหัวข้อแบบกดแล้วเด้งขยาย
  let activeDrawer = null;
  function toggleDrawer(name) {{
    const target = document.getElementById('drawer-' + name);
    const wasOpen = activeDrawer === name;
    closeDrawer();
    if (!wasOpen && target) {{
      target.classList.add('open');
      document.getElementById('tab-' + name).classList.add('active');
      activeDrawer = name;
    }}
  }}

  function closeDrawer() {{
    document.querySelectorAll('.pop-drawer').forEach(d => d.classList.remove('open'));
    document.querySelectorAll('.topic-btn').forEach(b => b.classList.remove('active'));
    activeDrawer = null;
  }}

  // พื้นหลังอวกาศ + กลุ่มดาววิ้งผ่าน + ดาวตก
  const spaceCanvas = document.getElementById('space-canvas');
  const sCtx = spaceCanvas.getContext('2d');
  let stars = [];
  let shootingStars = [];
  let bassEnergy = 0;

  function resizeSpace() {{
    spaceCanvas.width = window.innerWidth;
    spaceCanvas.height = window.innerHeight;
    stars = Array.from({{ length: 145 }}, () => ({{
      x: Math.random() * spaceCanvas.width,
      y: Math.random() * spaceCanvas.height,
      r: Math.random() * 2.2 + 0.8,
      vx: (Math.random() - 0.5) * 0.45,
      vy: (Math.random() - 0.5) * 0.45,
      twinkle: Math.random() * Math.PI * 2,
      speedTwinkle: 0.025 + Math.random() * 0.045,
      hue: [345, 192, 278, 48][Math.floor(Math.random() * 4)]
    }}));
  }}
  window.addEventListener('resize', resizeSpace);
  resizeSpace();

  function spawnShootingStar() {{
    shootingStars.push({{
      x: Math.random() * spaceCanvas.width * 0.85,
      y: Math.random() * spaceCanvas.height * 0.45,
      len: 105 + Math.random() * 90,
      speed: 11 + Math.random() * 8,
      alpha: 1
    }});
  }}
  setInterval(() => {{
    if (Math.random() < 0.72) spawnShootingStar();
  }}, 2100);

  function renderSpace() {{
    sCtx.clearRect(0, 0, spaceCanvas.width, spaceCanvas.height);
    sCtx.fillStyle = 'rgba(4, 6, 18, 0.78)';
    sCtx.fillRect(0, 0, spaceCanvas.width, spaceCanvas.height);

    const speedBoost = 1 + bassEnergy * 3.4;

    for (let i = 0; i < stars.length; i++) {{
      const st = stars[i];
      st.x += st.vx * speedBoost;
      st.y += st.vy * speedBoost;
      st.twinkle += st.speedTwinkle * (1 + bassEnergy * 2.2);

      if (st.x < 0) st.x = spaceCanvas.width;
      if (st.x > spaceCanvas.width) st.x = 0;
      if (st.y < 0) st.y = spaceCanvas.height;
      if (st.y > spaceCanvas.height) st.y = 0;

      const alpha = 0.35 + 0.65 * Math.abs(Math.sin(st.twinkle));
      const radius = st.r * (1 + bassEnergy * 0.85);

      sCtx.beginPath();
      sCtx.arc(st.x, st.y, radius, 0, Math.PI * 2);
      sCtx.fillStyle = `hsla(${{st.hue}}, 100%, 74%, ${{alpha}})`;
      sCtx.fill();

      for (let j = i + 1; j < stars.length; j++) {{
        const st2 = stars[j];
        const dx = st.x - st2.x;
        const dy = st.y - st2.y;
        const dist = Math.hypot(dx, dy);
        if (dist < 120) {{
          sCtx.beginPath();
          sCtx.moveTo(st.x, st.y);
          sCtx.lineTo(st2.x, st2.y);
          const lineAlpha = (1 - dist / 120) * (0.28 + bassEnergy * 0.38);
          sCtx.strokeStyle = `rgba(0, 217, 255, ${{lineAlpha}})`;
          sCtx.lineWidth = 0.9;
          sCtx.stroke();
        }}
      }}
    }}

    for (let i = shootingStars.length - 1; i >= 0; i--) {{
      const ss = shootingStars[i];
      ss.x += ss.speed;
      ss.y += ss.speed * 0.55;
      ss.alpha -= 0.022;

      const tailX = ss.x - ss.len;
      const tailY = ss.y - ss.len * 0.55;
      const sGrad = sCtx.createLinearGradient(ss.x, ss.y, tailX, tailY);
      sGrad.addColorStop(0, `rgba(255, 255, 255, ${{ss.alpha}})`);
      sGrad.addColorStop(0.5, `rgba(255, 208, 0, ${{ss.alpha * 0.75}})`);
      sGrad.addColorStop(1, 'rgba(255, 42, 95, 0)');

      sCtx.beginPath();
      sCtx.moveTo(ss.x, ss.y);
      sCtx.lineTo(tailX, tailY);
      sCtx.strokeStyle = sGrad;
      sCtx.lineWidth = 2.2;
      sCtx.stroke();

      if (ss.alpha <= 0) shootingStars.splice(i, 1);
    }}

    const bScale = 1 + bassEnergy * 0.14;
    logoBackdrop.style.transform = `translate(-50%, -50%) scale(${{bScale.toFixed(3)}})`;
    deckLogoRing.style.transform = `scale(${{(1 + bassEnergy * 0.12).toFixed(3)}})`;

    requestAnimationFrame(renderSpace);
  }}
  renderSpace();

  // Web Audio API + DSP + Built-in Synth
  const audioEl = document.getElementById('audio-el');
  let audioCtx, analyser, sourceNode;
  let bassFilter, midFilter, trebleFilter, masterGain;
  let delayNode, delayFeedback, delayWet, convolverNode, reverbWet;
  let isSynthMode = false, synthTimer = null, isPlaying = false, megaBassOn = false;

  function initAudioEngine() {{
    if (audioCtx) return;
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AudioContext();

    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 256;
    analyser.smoothingTimeConstant = 0.74;

    bassFilter = audioCtx.createBiquadFilter();
    bassFilter.type = 'lowshelf';
    bassFilter.frequency.value = 120;

    midFilter = audioCtx.createBiquadFilter();
    midFilter.type = 'peaking';
    midFilter.frequency.value = 1000;
    midFilter.Q.value = 1.0;

    trebleFilter = audioCtx.createBiquadFilter();
    trebleFilter.type = 'highshelf';
    trebleFilter.frequency.value = 6500;

    delayNode = audioCtx.createDelay(1.0);
    delayNode.delayTime.value = 0.28;
    delayFeedback = audioCtx.createGain();
    delayFeedback.gain.value = 0.35;
    delayWet = audioCtx.createGain();
    delayWet.gain.value = 0;
    delayNode.connect(delayFeedback);
    delayFeedback.connect(delayNode);
    delayNode.connect(delayWet);

    convolverNode = audioCtx.createConvolver();
    const rate = audioCtx.sampleRate;
    const length = rate * 2.2;
    const impulse = audioCtx.createBuffer(2, length, rate);
    for (let ch = 0; ch < 2; ch++) {{
      const data = impulse.getChannelData(ch);
      for (let i = 0; i < length; i++) {{
        data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / length, 2.4);
      }}
    }}
    convolverNode.buffer = impulse;
    reverbWet = audioCtx.createGain();
    reverbWet.gain.value = 0.15;
    convolverNode.connect(reverbWet);

    masterGain = audioCtx.createGain();
    masterGain.gain.value = 0.85;

    sourceNode = audioCtx.createMediaElementSource(audioEl);
    sourceNode.connect(bassFilter);
    bassFilter.connect(midFilter);
    midFilter.connect(trebleFilter);
    trebleFilter.connect(masterGain);
    trebleFilter.connect(delayNode);
    trebleFilter.connect(convolverNode);
    delayWet.connect(masterGain);
    reverbWet.connect(masterGain);
    masterGain.connect(analyser);
    analyser.connect(audioCtx.destination);
  }}

  function startSpaceSynth() {{
    initAudioEngine();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    stopSpaceSynth();
    isSynthMode = true;
    isPlaying = true;
    document.getElementById('btn-play-pause').textContent = '⏸';

    let step = 0;
    const notes = [110, 130.81, 146.83, 164.81, 196.00, 220.00, 261.63];

    synthTimer = setInterval(() => {{
      if (!isPlaying || !isSynthMode) return;
      const now = audioCtx.currentTime;

      if (step % 4 === 0) {{
        const kick = audioCtx.createOscillator();
        const kGain = audioCtx.createGain();
        kick.type = 'sine';
        kick.frequency.setValueAtTime(150, now);
        kick.frequency.exponentialRampToValueAtTime(35, now + 0.18);
        kGain.gain.setValueAtTime(0.95, now);
        kGain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
        kick.connect(kGain);
        kGain.connect(bassFilter);
        kick.start(now);
        kick.stop(now + 0.25);
      }}

      if (step % 2 === 1) {{
        const bufSize = audioCtx.sampleRate * 0.05;
        const buf = audioCtx.createBuffer(1, bufSize, audioCtx.sampleRate);
        const d = buf.getChannelData(0);
        for (let i = 0; i < bufSize; i++) d[i] = Math.random() * 2 - 1;
        const noise = audioCtx.createBufferSource();
        noise.buffer = buf;
        const hp = audioCtx.createBiquadFilter();
        hp.type = 'highpass';
        hp.frequency.value = 7200;
        const nGain = audioCtx.createGain();
        nGain.gain.setValueAtTime(0.22, now);
        nGain.gain.exponentialRampToValueAtTime(0.001, now + 0.05);
        noise.connect(hp);
        hp.connect(nGain);
        nGain.connect(trebleFilter);
        noise.start(now);
      }}

      const osc = audioCtx.createOscillator();
      const oGain = audioCtx.createGain();
      osc.type = step % 3 === 0 ? 'sawtooth' : 'triangle';
      const freq = notes[(step * 2) % notes.length] * (step % 8 === 0 ? 2 : 1);
      osc.frequency.setValueAtTime(freq, now);
      oGain.gain.setValueAtTime(0.22, now);
      oGain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.connect(oGain);
      oGain.connect(midFilter);
      osc.start(now);
      osc.stop(now + 0.23);

      step++;
    }}, 175);
  }}

  function stopSpaceSynth() {{
    if (synthTimer) {{
      clearInterval(synthTimer);
      synthTimer = null;
    }}
    isSynthMode = false;
  }}

  // กราฟเสียง Spectrum Analyzer เด้งต่างระดับชัดๆ (พื้นหลังโปร่งใสเห็นอวกาศด้านหลัง)
  const specCanvas = document.getElementById('spectrum-canvas');
  const ctx = specCanvas.getContext('2d');
  let vizMode = 'bars';
  let peakCaps = new Array(64).fill(0);

  function setVizMode(mode, btn) {{
    vizMode = mode;
    document.querySelectorAll('.viz-switch-floating .mini-chip').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }}

  function renderSpectrum() {{
    const rect = specCanvas.parentElement.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0 && (specCanvas.width !== rect.width || specCanvas.height !== rect.height)) {{
      specCanvas.width = rect.width;
      specCanvas.height = rect.height;
    }}

    const W = specCanvas.width;
    const H = specCanvas.height;
    ctx.clearRect(0, 0, W, H);

    let freqData = new Uint8Array(128);
    if (analyser && isPlaying) {{
      analyser.getByteFrequencyData(freqData);
    }} else {{
      const t = Date.now() * 0.004;
      for (let i = 0; i < 64; i++) {{
        freqData[i] = Math.max(8, Math.abs(Math.sin(t + i * 0.35)) * 42 + 12);
      }}
    }}

    let bassSum = 0;
    for (let i = 0; i < 6; i++) bassSum += freqData[i];
    bassEnergy = bassSum / (6 * 255);

    const barCount = Math.max(24, Math.min(48, Math.floor(W / 12)));
    const gap = 4;
    const barWidth = Math.max(3, (W - gap * (barCount + 1)) / barCount);

    if (vizMode === 'bars') {{
      for (let i = 0; i < barCount; i++) {{
        const stairBoost = (i % 2 === 0 ? 1.14 : 0.86);
        const val = Math.min(1, (freqData[i] / 255) * stairBoost);
        const barH = Math.max(8, val * (H - 36));
        const x = gap + i * (barWidth + gap);
        const y = H - barH - 16;

        const grad = ctx.createLinearGradient(0, H - 16, 0, y);
        grad.addColorStop(0.0, '#00d9ff');
        grad.addColorStop(0.35, '#b026ff');
        grad.addColorStop(0.72, '#ff2a5f');
        grad.addColorStop(1.0, '#ffd000');

        ctx.fillStyle = grad;
        ctx.shadowColor = val > 0.65 ? '#ffd000' : '#00d9ff';
        ctx.shadowBlur = 12 * val;

        const segH = 5;
        const segGap = 2.5;
        for (let sy = H - 16; sy > y; sy -= (segH + segGap)) {{
          ctx.fillRect(x, sy - segH, barWidth, segH);
        }}

        if (barH > peakCaps[i]) peakCaps[i] = barH;
        else peakCaps[i] = Math.max(0, peakCaps[i] - 2.6);

        ctx.shadowBlur = 6;
        ctx.shadowColor = '#ffffff';
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(x, H - peakCaps[i] - 21, barWidth, 3);
      }}
      ctx.shadowBlur = 0;
    }} else if (vizMode === 'mirror') {{
      const midY = H / 2;
      for (let i = 0; i < barCount; i++) {{
        const val = freqData[i] / 255;
        const halfH = Math.max(5, val * (H * 0.42));
        const x = gap + i * (barWidth + gap);
        const grad = ctx.createLinearGradient(0, midY - halfH, 0, midY + halfH);
        grad.addColorStop(0, '#ffd000');
        grad.addColorStop(0.28, '#ff2a5f');
        grad.addColorStop(0.5, '#ffffff');
        grad.addColorStop(0.72, '#b026ff');
        grad.addColorStop(1, '#00d9ff');
        ctx.fillStyle = grad;
        ctx.fillRect(x, midY - halfH, barWidth, halfH * 2);
      }}
    }} else if (vizMode === 'wave') {{
      ctx.beginPath();
      for (let i = 0; i < barCount; i++) {{
        const val = freqData[i] / 255;
        const x = (i / (barCount - 1)) * W;
        const y = H - 20 - val * (H - 46);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }}
      ctx.strokeStyle = '#ffd000';
      ctx.lineWidth = 3.5;
      ctx.shadowColor = '#ff2a5f';
      ctx.shadowBlur = 14;
      ctx.stroke();
      ctx.shadowBlur = 0;
    }}

    requestAnimationFrame(renderSpectrum);
  }}
  renderSpectrum();

  // DSP Controls
  document.getElementById('master-vol').addEventListener('input', (e) => {{
    initAudioEngine();
    masterGain.gain.value = parseFloat(e.target.value);
  }});

  document.getElementById('eq-bass').addEventListener('input', (e) => {{
    initAudioEngine();
    const v = parseFloat(e.target.value);
    bassFilter.gain.value = v + (megaBassOn ? 8 : 0);
    document.getElementById('val-bass').textContent = `${{v}} dB`;
  }});

  document.getElementById('eq-mid').addEventListener('input', (e) => {{
    initAudioEngine();
    const v = parseFloat(e.target.value);
    midFilter.gain.value = v;
    document.getElementById('val-mid').textContent = `${{v}} dB`;
  }});

  document.getElementById('eq-treble').addEventListener('input', (e) => {{
    initAudioEngine();
    const v = parseFloat(e.target.value);
    trebleFilter.gain.value = v;
    document.getElementById('val-treble').textContent = `${{v}} dB`;
  }});

  document.getElementById('fx-echo').addEventListener('input', (e) => {{
    initAudioEngine();
    const v = parseFloat(e.target.value);
    delayWet.gain.value = v;
    document.getElementById('val-echo').textContent = `${{Math.round((v / 0.65) * 100)}}%`;
  }});

  document.getElementById('fx-reverb').addEventListener('input', (e) => {{
    initAudioEngine();
    const v = parseFloat(e.target.value);
    reverbWet.gain.value = v;
    document.getElementById('val-reverb').textContent = `${{Math.round((v / 0.85) * 100)}}%`;
  }});

  document.getElementById('fx-speed').addEventListener('input', (e) => {{
    const v = parseFloat(e.target.value);
    audioEl.playbackRate = v;
    document.getElementById('val-speed').textContent = `${{v.toFixed(2)}}x`;
  }});

  function toggleMegaBass() {{
    initAudioEngine();
    megaBassOn = !megaBassOn;
    const btn = document.getElementById('btn-mega-bass');
    const baseBass = parseFloat(document.getElementById('eq-bass').value);
    if (megaBassOn) {{
      btn.classList.add('on');
      btn.textContent = '🔥 MEGA BASS: ON (+8dB)';
      bassFilter.gain.value = baseBass + 8;
    }} else {{
      btn.classList.remove('on');
      btn.textContent = '🔥 MEGA BASS: OFF';
      bassFilter.gain.value = baseBass;
    }}
  }}

  function applyPreset(name) {{
    initAudioEngine();
    const presets = {{
      flat:      {{ b: 0, m: 0, t: 0, e: 0, r: 0.15, s: 1.0 }},
      club:      {{ b: 9, m: -2, t: 5, e: 0.12, r: 0.25, s: 1.0 }},
      space:     {{ b: 4, m: 1, t: 6, e: 0.38, r: 0.65, s: 0.95 }},
      nightcore: {{ b: 4, m: 2, t: 6, e: 0.08, r: 0.20, s: 1.25 }}
    }};
    const p = presets[name];
    if (!p) return;
    document.getElementById('eq-bass').value = p.b;
    document.getElementById('eq-mid').value = p.m;
    document.getElementById('eq-treble').value = p.t;
    document.getElementById('fx-echo').value = p.e;
    document.getElementById('fx-reverb').value = p.r;
    document.getElementById('fx-speed').value = p.s;
    ['eq-bass', 'eq-mid', 'eq-treble', 'fx-echo', 'fx-reverb', 'fx-speed'].forEach(id => {{
      document.getElementById(id).dispatchEvent(new Event('input'));
    }});
  }}

  // Playlist & หน้าหลัก.py
  let playlist = [
    {{ title: 'Cosmic Synth Demo', artist: 'Ta101 Space Synth', url: '__SYNTH__' }},
    ...INITIAL_TRACKS
  ];
  let currentIndex = 0;

  if (SOURCE_INFO) {{
    document.getElementById('source-badge').textContent = `โหลดจาก ${{SOURCE_INFO}} (${{INITIAL_TRACKS.length}} เพลง)`;
  }}

  function renderPlaylist() {{
    const box = document.getElementById('playlist-container');
    box.innerHTML = '';
    playlist.forEach((tr, idx) => {{
      const row = document.createElement('div');
      row.className = 'track-row' + (idx === currentIndex ? ' active' : '');
      row.innerHTML = `
        <div style="overflow:hidden; padding-right:8px;">
          <div style="font-size:0.84rem; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${{idx + 1}}. ${{tr.title}}</div>
          <div style="font-size:0.72rem; color:#cbd5e1;">${{tr.artist}}</div>
        </div>
        <span style="color:var(--neon-gold);">${{idx === currentIndex && isPlaying ? '🔊' : '▶'}}</span>
      `;
      row.onclick = () => {{ playTrack(idx); closeDrawer(); }};
      box.appendChild(row);
    }});
  }}

  function playTrack(idx) {{
    initAudioEngine();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    currentIndex = idx;
    const track = playlist[idx];
    document.getElementById('current-title').textContent = track.title;
    document.getElementById('current-artist').textContent = track.artist;

    if (track.url === '__SYNTH__') {{
      audioEl.pause();
      startSpaceSynth();
    }} else {{
      stopSpaceSynth();
      audioEl.src = track.url;
      audioEl.playbackRate = parseFloat(document.getElementById('fx-speed').value);
      audioEl.play().then(() => {{
        isPlaying = true;
        document.getElementById('btn-play-pause').textContent = '⏸';
        renderPlaylist();
      }}).catch(() => {{
        alert('ไม่สามารถเล่นลิงก์นี้ได้: ' + track.url);
      }});
    }}
    renderPlaylist();
  }}

  function togglePlay() {{
    initAudioEngine();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const track = playlist[currentIndex];
    if (track.url === '__SYNTH__') {{
      if (isPlaying) {{
        isPlaying = false;
        stopSpaceSynth();
        document.getElementById('btn-play-pause').textContent = '▶';
      }} else {{
        startSpaceSynth();
      }}
      renderPlaylist();
      return;
    }}
    if (audioEl.paused) {{
      if (!audioEl.src) {{ playTrack(currentIndex); return; }}
      audioEl.play();
      isPlaying = true;
      document.getElementById('btn-play-pause').textContent = '⏸';
    }} else {{
      audioEl.pause();
      isPlaying = false;
      document.getElementById('btn-play-pause').textContent = '▶';
    }}
    renderPlaylist();
  }}

  function nextTrack() {{ playTrack((currentIndex + 1) % playlist.length); }}
  function prevTrack() {{ playTrack((currentIndex - 1 + playlist.length) % playlist.length); }}
  audioEl.addEventListener('ended', nextTrack);

  function fmtTime(sec) {{
    if (!isFinite(sec)) return '00:00';
    const m = Math.floor(sec / 60).toString().padStart(2, '0');
    const s = Math.floor(sec % 60).toString().padStart(2, '0');
    return `${{m}}:${{s}}`;
  }}

  audioEl.addEventListener('timeupdate', () => {{
    if (audioEl.duration) {{
      document.getElementById('seek-bar').value = (audioEl.currentTime / audioEl.duration) * 100;
      document.getElementById('time-cur').textContent = fmtTime(audioEl.currentTime);
      document.getElementById('time-dur').textContent = fmtTime(audioEl.duration);
    }}
  }});

  document.getElementById('seek-bar').addEventListener('input', (e) => {{
    if (audioEl.duration) {{
      audioEl.currentTime = (parseFloat(e.target.value) / 100) * audioEl.duration;
    }}
  }});

  async function fetchFromGithubUrl() {{
    const input = document.getElementById('gh-url-input').value.trim();
    if (!input) return;
    const rawUrl = input.replace('github.com', 'raw.githubusercontent.com').replace('/blob/', '/');
    try {{
      const res = await fetch(rawUrl);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const codeText = await res.text();
      const baseUrl = rawUrl.substring(0, rawUrl.lastIndexOf('/') + 1);
      const urlRegex = /["']([^"']+\.(?:mp3|wav|ogg|m4a|flac)(?:\?[^"']*)?)["']/gi;
      let match, added = 0;
      const seen = new Set(playlist.map(p => p.url));
      while ((match = urlRegex.exec(codeText)) !== null) {{
        let u = match[1];
        if (!u.startsWith('http')) u = new URL(u.replace(/^\.\//, ''), baseUrl).href;
        if (!seen.has(u)) {{
          seen.add(u);
          const name = decodeURIComponent(u.split('/').pop().split('?')[0]);
          playlist.push({{ title: name, artist: 'GitHub: หน้าหลัก.py', url: u }});
          added++;
        }}
      }}
      renderPlaylist();
      document.getElementById('source-badge').textContent = `ดึงเพิ่ม +${{added}} เพลง`;
    }} catch (err) {{
      alert('ดึงไฟล์จาก GitHub ไม่สำเร็จ: ' + err.message);
    }}
  }}

  document.getElementById('local-audio-input').addEventListener('change', (e) => {{
    Array.from(e.target.files).forEach(f => {{
      playlist.push({{ title: f.name, artist: 'Local File', url: URL.createObjectURL(f) }});
    }});
    renderPlaylist();
  }});

  function loadBuiltInSynth() {{
    playlist.unshift({{ title: 'Cosmic Synth Demo', artist: 'Ta101 Space Synth', url: '__SYNTH__' }});
    playTrack(0);
    closeDrawer();
  }}

  renderPlaylist();
</script>
</body>
</html>
"""

components.html(html_code, height=820, scrolling=False)
