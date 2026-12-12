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
    page_title="Cosmic Deck Audio Player",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ซ่อนขอบและเมนูมาตรฐานของ Streamlit เพื่อให้แสดงผลเต็มหน้าจอเหมือนแอปเครื่องเสียงจริง
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    .block-container {
        padding: 0 !important;
        max-width: 100% !important;
    }
    iframe {
        display: block;
        border: none;
    }
</style>
""", unsafe_allow_html=True)

# 1. โหลดไฟล์ logo1.png จากโฟลเดอร์เดียวกับ app.py แปลงเป็น Base64
def get_logo_data_uri(filename="logo1.png"):
    if os.path.exists(filename):
        with open(filename, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/png;base64,{b64}"
    return ""

# 2. ฟังก์ชันสกัดรายชื่อเพลงและลิงก์เสียงจากโค้ด Python (หน้าหลัก.py)
def parse_python_tracks(code_text, raw_base_url=""):
    tracks = []
    if not code_text:
        return tracks

    # วิธีที่ 1: ลองอ่านตัวแปร list/dict จาก AST ของ Python โดยตรง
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

    # วิธีที่ 2: ใช้ Regex ค้นหา URL หรือไฟล์เสียงทั้งหมดใน หน้าหลัก.py เผื่อกรณีโค้ดมีฟังก์ชันซับซ้อน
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

    # แปลง Relative Path ให้เป็น GitHub Raw URL อัตโนมัติถ้าดึงมาจาก GitHub
    normalized = []
    for t in tracks:
        u = t["url"]
        if not u.startswith("http") and not u.startswith("data:"):
            if raw_base_url:
                u = urllib.parse.urljoin(raw_base_url, u.lstrip("./"))
        normalized.append({"title": t["title"], "artist": t["artist"], "url": u})
    return normalized

# 3. โหลดเพลงจากไฟล์ หน้าหลัก.py ในเครื่อง (บน GitHub Repo) หรือจาก GitHub URL
def load_initial_tracks():
    local_file = "หน้าหลัก.py"
    # ตรวจสอบ Environment Variable เผื่อผู้ใช้ตั้งค่า GITHUB_PY_URL ใน Streamlit Secrets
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

# 4. โค้ด UI + Web Audio DSP + Canvas Space & Spectrum Analyzer
html_code = f"""
<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Prompt:wght@300;400;600&display=swap');

  :root {{
    --bg-deep: #04060e;
    --panel-bg: rgba(10, 16, 36, 0.72);
    --border-glow: rgba(56, 189, 248, 0.35);
    --cyan: #38bdf8;
    --purple: #a855f7;
    --pink: #ec4899;
    --emerald: #10b981;
    --text-main: #f1f5f9;
    --text-dim: #94a3b8;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg-deep);
    color: var(--text-main);
    font-family: 'Prompt', sans-serif;
    min-height: 100vh;
    overflow-x: hidden;
    position: relative;
  }}

  /* Canvas อวกาศและกลุ่มดาววิ้งผ่าน */
  #space-canvas {{
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 0;
    pointer-events: none;
  }}

  /* พื้นหลัง logo1.png แบบโปร่งแสงเต้นตามจังหวะ */
  #logo-backdrop {{
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%) scale(1);
    width: min(65vw, 520px);
    height: min(65vw, 520px);
    z-index: 1;
    pointer-events: none;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0.28;
    transition: opacity 0.15s ease;
    filter: drop-shadow(0 0 35px rgba(56, 189, 248, 0.45));
  }}

  #logo-backdrop img {{
    width: 100%;
    height: 100%;
    object-fit: contain;
    border-radius: 50%;
  }}

  .app-shell {{
    position: relative;
    z-index: 2;
    max-width: 1280px;
    margin: 0 auto;
    padding: 18px 20px 32px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}

  /* Header Bar */
  .top-bar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    background: var(--panel-bg);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border-glow);
    border-radius: 16px;
    padding: 12px 20px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.55);
  }}

  .brand {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}

  .brand-badge {{
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, var(--cyan), var(--purple));
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'Orbitron', sans-serif;
    font-weight: 900;
    font-size: 16px;
    color: #fff;
    box-shadow: 0 0 16px rgba(168, 85, 247, 0.5);
  }}

  .brand h1 {{
    font-family: 'Orbitron', sans-serif;
    font-size: 1.15rem;
    letter-spacing: 1.5px;
    background: linear-gradient(90deg, #38bdf8, #c084fc, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}

  .logo-controls {{
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 0.82rem;
    color: var(--text-dim);
  }}

  /* Grid หลัก */
  .main-grid {{
    display: grid;
    grid-template-columns: 1.45fr 1fr;
    gap: 16px;
  }}

  @media (max-width: 920px) {{
    .main-grid {{ grid-template-columns: 1fr; }}
  }}

  .card {{
    background: var(--panel-bg);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border-glow);
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
  }}

  .card-title {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.85rem;
    letter-spacing: 1px;
    color: var(--cyan);
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}

  /* จอกราฟเสียง Spectrum Analyzer */
  .visualizer-wrap {{
    position: relative;
    width: 100%;
    height: 250px;
    border-radius: 14px;
    overflow: hidden;
    background: rgba(3, 7, 18, 0.78);
    border: 1px solid rgba(168, 85, 247, 0.35);
    box-shadow: inset 0 0 28px rgba(0, 0, 0, 0.85);
  }}

  #spectrum-canvas {{
    width: 100%;
    height: 100%;
    display: block;
  }}

  .viz-modes {{
    display: flex;
    gap: 6px;
  }}

  .chip-btn {{
    background: rgba(30, 41, 59, 0.8);
    color: var(--text-dim);
    border: 1px solid rgba(148, 163, 184, 0.25);
    padding: 4px 10px;
    border-radius: 8px;
    font-size: 0.75rem;
    cursor: pointer;
    transition: all 0.2s;
    font-family: 'Prompt', sans-serif;
  }}

  .chip-btn.active, .chip-btn:hover {{
    background: rgba(56, 189, 248, 0.22);
    color: #fff;
    border-color: var(--cyan);
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.3);
  }}

  /* Player Transport */
  .track-now {{
    margin-top: 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }}

  .track-name {{
    font-size: 1.05rem;
    font-weight: 600;
    color: #fff;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .track-sub {{
    font-size: 0.8rem;
    color: var(--cyan);
  }}

  .progress-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 12px 0;
    font-family: 'Orbitron', sans-serif;
    font-size: 0.75rem;
    color: var(--text-dim);
  }}

  input[type="range"] {{
    -webkit-appearance: none;
    appearance: none;
    background: rgba(51, 65, 85, 0.8);
    height: 6px;
    border-radius: 999px;
    outline: none;
    cursor: pointer;
  }}

  input[type="range"]::-webkit-slider-thumb {{
    -webkit-appearance: none;
    width: 15px;
    height: 15px;
    border-radius: 50%;
    background: var(--cyan);
    box-shadow: 0 0 10px var(--cyan);
    cursor: pointer;
  }}

  #seek-bar {{ flex: 1; }}

  .transport-buttons {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
    margin-top: 6px;
  }}

  .btn-ctrl {{
    background: rgba(30, 41, 59, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: #fff;
    width: 42px;
    height: 42px;
    border-radius: 50%;
    font-size: 1rem;
    cursor: pointer;
    transition: 0.2s;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .btn-ctrl:hover {{
    border-color: var(--cyan);
    transform: translateY(-2px);
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.45);
  }}

  .btn-play {{
    width: 54px;
    height: 54px;
    background: linear-gradient(135deg, var(--cyan), var(--purple));
    border: none;
    font-size: 1.25rem;
    box-shadow: 0 0 20px rgba(168, 85, 247, 0.55);
  }}

  /* DSP Audio Rack */
  .dsp-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-top: 10px;
  }}

  .dsp-box {{
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 12px;
    padding: 10px;
    text-align: center;
  }}

  .dsp-label {{
    font-size: 0.75rem;
    color: var(--text-dim);
    margin-bottom: 4px;
  }}

  .dsp-val {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.8rem;
    color: var(--cyan);
    margin-bottom: 6px;
  }}

  .dsp-box input[type="range"] {{
    width: 100%;
  }}

  .preset-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 12px;
  }}

  .mega-bass-btn {{
    background: linear-gradient(90deg, #ec4899, #8b5cf6);
    color: #fff;
    border: none;
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    box-shadow: 0 0 12px rgba(236, 72, 153, 0.4);
  }}

  .mega-bass-btn.off {{
    background: rgba(30, 41, 59, 0.85);
    box-shadow: none;
    color: var(--text-dim);
    border: 1px solid rgba(148, 163, 184, 0.25);
  }}

  /* GitHub & Playlist Panel */
  .gh-input-group {{
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
  }}

  .gh-input {{
    flex: 1;
    background: rgba(15, 23, 42, 0.9);
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: #fff;
    padding: 8px 12px;
    border-radius: 10px;
    font-size: 0.82rem;
    font-family: 'Prompt', sans-serif;
  }}

  .btn-action {{
    background: linear-gradient(135deg, #0284c7, #7c3aed);
    color: #fff;
    border: none;
    padding: 8px 14px;
    border-radius: 10px;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }}

  .playlist-box {{
    max-height: 290px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 8px;
    padding-right: 4px;
  }}

  .track-item {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 12px;
    border-radius: 10px;
    background: rgba(15, 23, 42, 0.65);
    border: 1px solid transparent;
    cursor: pointer;
    transition: 0.18s;
  }}

  .track-item:hover {{
    background: rgba(30, 41, 59, 0.85);
    border-color: rgba(56, 189, 248, 0.35);
  }}

  .track-item.active {{
    background: rgba(56, 189, 248, 0.18);
    border-color: var(--cyan);
  }}

  .track-item-title {{
    font-size: 0.85rem;
    font-weight: 500;
  }}

  .track-item-meta {{
    font-size: 0.72rem;
    color: var(--text-dim);
  }}

  .file-upload-label {{
    display: inline-block;
    background: rgba(30, 41, 59, 0.9);
    border: 1px dashed var(--cyan);
    color: var(--cyan);
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 0.76rem;
    cursor: pointer;
    text-align: center;
  }}
</style>
</head>
<body>

<canvas id="space-canvas"></canvas>

<!-- พื้นหลัง logo1.png โปร่งแสง -->
<div id="logo-backdrop"></div>

<div class="app-shell">
  <!-- Header -->
  <div class="top-bar">
    <div class="brand">
      <div class="brand-badge">CD</div>
      <div>
        <h1>COSMIC DECK AUDIO</h1>
        <div style="font-size:0.75rem; color:#94a3b8;">Space Visualizer & GitHub Python Streamer</div>
      </div>
    </div>
    <div class="logo-controls">
      <span>ความโปร่งแสงโลโก้:</span>
      <input type="range" id="logo-opacity" min="0.05" max="0.85" step="0.02" value="0.28" style="width:90px;">
      <label class="file-upload-label">
        เปลี่ยน logo1.png
        <input type="file" id="logo-file-input" accept="image/*" style="display:none;">
      </label>
    </div>
  </div>

  <!-- Main Workspace -->
  <div class="main-grid">
    <!-- Left Column: Spectrum Visualizer + Transport + DSP Effects -->
    <div style="display:flex; flex-direction:column; gap:16px;">
      <div class="card">
        <div class="card-title">
          <span>SPECTRUM ANALYZER // REAL-TIME FREQUENCY</span>
          <div class="viz-modes">
            <button class="chip-btn active" onclick="setVizMode('bars', this)">แท่งต่างระดับ</button>
            <button class="chip-btn" onclick="setVizMode('mirror', this)">คลื่นสมมาตร</button>
            <button class="chip-btn" onclick="setVizMode('wave', this)">เส้นพลังงาน</button>
          </div>
        </div>

        <div class="visualizer-wrap">
          <canvas id="spectrum-canvas"></canvas>
        </div>

        <div class="track-now">
          <div style="overflow:hidden;">
            <div class="track-name" id="current-title">Cosmic Synth Demo (กด Play เพื่อทดสอบเสียง)</div>
            <div class="track-sub" id="current-artist">Built-in Space Synthesizer</div>
          </div>
          <div style="display:flex; align-items:center; gap:8px;">
            <span style="font-size:0.75rem; color:#94a3b8;">VOL</span>
            <input type="range" id="master-vol" min="0" max="1.2" step="0.02" value="0.85" style="width:80px;">
          </div>
        </div>

        <div class="progress-row">
          <span id="time-cur">00:00</span>
          <input type="range" id="seek-bar" min="0" max="100" value="0" step="0.1">
          <span id="time-dur">00:00</span>
        </div>

        <div class="transport-buttons">
          <button class="btn-ctrl" onclick="prevTrack()" title="เพลงก่อนหน้า">⏮</button>
          <button class="btn-ctrl btn-play" id="btn-play-pause" onclick="togglePlay()" title="เล่น/หยุด">▶</button>
          <button class="btn-ctrl" onclick="nextTrack()" title="เพลงถัดไป">⏭</button>
        </div>
      </div>

      <!-- DSP Effects Rack -->
      <div class="card">
        <div class="card-title">
          <span>DSP AUDIO EFFECTS RACK</span>
          <button id="btn-mega-bass" class="mega-bass-btn off" onclick="toggleMegaBass()">🔥 MEGA BASS: OFF</button>
        </div>

        <div class="dsp-grid">
          <div class="dsp-box">
            <div class="dsp-label">BASS (60Hz)</div>
            <div class="dsp-val" id="val-bass">0 dB</div>
            <input type="range" id="eq-bass" min="-12" max="15" step="1" value="0">
          </div>
          <div class="dsp-box">
            <div class="dsp-label">MID (1kHz)</div>
            <div class="dsp-val" id="val-mid">0 dB</div>
            <input type="range" id="eq-mid" min="-12" max="15" step="1" value="0">
          </div>
          <div class="dsp-box">
            <div class="dsp-label">TREBLE (8kHz)</div>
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

        <div class="preset-row">
          <button class="chip-btn" onclick="applyPreset('flat')">Flat</button>
          <button class="chip-btn" onclick="applyPreset('club')">Club Bass</button>
          <button class="chip-btn" onclick="applyPreset('space')">Deep Space</button>
          <button class="chip-btn" onclick="applyPreset('vocal')">Clear Vocal</button>
          <button class="chip-btn" onclick="applyPreset('nightcore')">Nightcore</button>
        </div>
      </div>
    </div>

    <!-- Right Column: GitHub หน้าหลัก.py Loader & Playlist -->
    <div class="card" style="display:flex; flex-direction:column;">
      <div class="card-title">
        <span>GITHUB PLAYLIST // หน้าหลัก.py</span>
        <span id="source-badge" style="font-size:0.7rem; color:#10b981;">พร้อมใช้งาน</span>
      </div>

      <div class="gh-input-group">
        <input type="text" id="gh-url-input" class="gh-input" placeholder="วางลิงก์ GitHub ไฟล์ หน้าหลัก.py ที่นี่..." />
        <button class="btn-action" onclick="fetchFromGithubUrl()">ดึงเพลง</button>
        <button class="btn-action" onclick="fetchFromGithubUrl()">ดึงเพลง</button>
      </div>

      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <label class="file-upload-label" style="flex:1; margin-right:6px;">
          + เพิ่มไฟล์เพลงจากเครื่อง (.mp3 / .wav)
          <input type="file" id="local-audio-input" accept="audio/*" multiple style="display:none;">
        </label>
        <button class="chip-btn" onclick="loadBuiltInSynth()">+ เพลงอวกาศทดสอบ</button>
      </div>

      <div class="playlist-box" id="playlist-container"></div>
    </div>
  </div>
</div>

<audio id="audio-el" crossorigin="anonymous"></audio>

<script>
  const INITIAL_LOGO = {logo_json};
  const INITIAL_TRACKS = {tracks_json};
  const SOURCE_INFO = {source_json};

  // ตั้งค่าโลโก้พื้นหลัง logo1.png (หรือโลโก้อวกาศ SVG สำรองหากยังไม่ได้อัปโหลด logo1.png)
  const logoBackdrop = document.getElementById('logo-backdrop');
  function setLogoImage(src) {{
    if (src) {{
      logoBackdrop.innerHTML = `<img src="${{src}}" alt="logo1.png" />`;
    }} else {{
      logoBackdrop.innerHTML = `
        <svg viewBox="0 0 200 200" width="100%" height="100%">
          <defs>
            <radialGradient id="planetGrad" cx="35%" cy="35%" r="65%">
              <stop offset="0%" stop-color="#38bdf8"/>
              <stop offset="55%" stop-color="#8b5cf6"/>
              <stop offset="100%" stop-color="#1e1b4b"/>
            </radialGradient>
          </defs>
          <circle cx="100" cy="100" r="52" fill="url(#planetGrad)"/>
          <ellipse cx="100" cy="100" rx="88" ry="22" fill="none" stroke="#38bdf8" stroke-width="5" transform="rotate(-22 100 100)"/>
          <text x="100" y="106" text-anchor="middle" fill="#ffffff" font-family="Orbitron, sans-serif" font-weight="900" font-size="18">LOGO 1</text>
        </svg>`;
    }}
  }}
  setLogoImage(INITIAL_LOGO);

  document.getElementById('logo-opacity').addEventListener('input', (e) => {{
    logoBackdrop.style.opacity = e.target.value;
  }});

  document.getElementById('logo-file-input').addEventListener('change', (e) => {{
    const file = e.target.files[0];
    if (file) {{
      const reader = new FileReader();
      reader.onload = (ev) => setLogoImage(ev.target.result);
      reader.readAsDataURL(file);
    }}
  }});

  // ==========================================
  // 1. ระบบพื้นหลังอวกาศ & กลุ่มดาววิ้งผ่าน (Constellations)
  // ==========================================
  const spaceCanvas = document.getElementById('space-canvas');
  const sCtx = spaceCanvas.getContext('2d');
  let stars = [];
  let shootingStars = [];
  let bassEnergy = 0;

  function resizeSpace() {{
    spaceCanvas.width = window.innerWidth;
    spaceCanvas.height = window.innerHeight;
    stars = Array.from({{ length: 130 }}, () => ({{
      x: Math.random() * spaceCanvas.width,
      y: Math.random() * spaceCanvas.height,
      r: Math.random() * 2 + 0.6,
      vx: (Math.random() - 0.5) * 0.35,
      vy: (Math.random() - 0.5) * 0.35,
      twinkle: Math.random() * Math.PI * 2,
      speedTwinkle: 0.02 + Math.random() * 0.04,
      hue: Math.random() > 0.5 ? 200 : 275
    }}));
  }}
  window.addEventListener('resize', resizeSpace);
  resizeSpace();

  function spawnShootingStar() {{
    shootingStars.push({{
      x: Math.random() * spaceCanvas.width * 0.8,
      y: Math.random() * spaceCanvas.height * 0.4,
      len: 90 + Math.random() * 90,
      speed: 10 + Math.random() * 8,
      alpha: 1
    }});
  }}
  setInterval(() => {{
    if (Math.random() < 0.65) spawnShootingStar();
  }}, 2600);

  function renderSpace() {{
    sCtx.fillStyle = 'rgba(4, 6, 14, 0.45)';
    sCtx.fillRect(0, 0, spaceCanvas.width, spaceCanvas.height);

    // Nebula glow
    const grad = sCtx.createRadialGradient(
      spaceCanvas.width * 0.5, spaceCanvas.height * 0.5, 40,
      spaceCanvas.width * 0.5, spaceCanvas.height * 0.5, spaceCanvas.width * 0.65
    );
    grad.addColorStop(0, `rgba(88, 28, 135, ${{0.14 + bassEnergy * 0.16}})`);
    grad.addColorStop(0.5, `rgba(14, 116, 144, ${{0.08 + bassEnergy * 0.1}})`);
    grad.addColorStop(1, 'rgba(4, 6, 14, 0)');
    sCtx.fillStyle = grad;
    sCtx.fillRect(0, 0, spaceCanvas.width, spaceCanvas.height);

    const speedBoost = 1 + bassEnergy * 3.2;

    for (let i = 0; i < stars.length; i++) {{
      const st = stars[i];
      st.x += st.vx * speedBoost;
      st.y += st.vy * speedBoost;
      st.twinkle += st.speedTwinkle * (1 + bassEnergy * 2);

      if (st.x < 0) st.x = spaceCanvas.width;
      if (st.x > spaceCanvas.width) st.x = 0;
      if (st.y < 0) st.y = spaceCanvas.height;
      if (st.y > spaceCanvas.height) st.y = 0;

      const alpha = 0.35 + 0.65 * Math.abs(Math.sin(st.twinkle));
      const radius = st.r * (1 + bassEnergy * 0.75);

      sCtx.beginPath();
      sCtx.arc(st.x, st.y, radius, 0, Math.PI * 2);
      sCtx.fillStyle = `hsla(${{st.hue}}, 95%, 80%, ${{alpha}})`;
      sCtx.fill();

      // วาดเส้นเชื่อมกลุ่มดาว (Constellation lines)
      for (let j = i + 1; j < stars.length; j++) {{
        const st2 = stars[j];
        const dx = st.x - st2.x;
        const dy = st.y - st2.y;
        const dist = Math.hypot(dx, dy);
        if (dist < 115) {{
          sCtx.beginPath();
          sCtx.moveTo(st.x, st.y);
          sCtx.lineTo(st2.x, st2.y);
          const lineAlpha = (1 - dist / 115) * (0.22 + bassEnergy * 0.35);
          sCtx.strokeStyle = `rgba(56, 189, 248, ${{lineAlpha}})`;
          sCtx.lineWidth = 0.8;
          sCtx.stroke();
        }}
      }}
    }}

    // ดาวตกวิ่งผ่าน
    for (let i = shootingStars.length - 1; i >= 0; i--) {{
      const ss = shootingStars[i];
      ss.x += ss.speed;
      ss.y += ss.speed * 0.55;
      ss.alpha -= 0.022;

      const tailX = ss.x - ss.len;
      const tailY = ss.y - ss.len * 0.55;
      const sGrad = sCtx.createLinearGradient(ss.x, ss.y, tailX, tailY);
      sGrad.addColorStop(0, `rgba(255, 255, 255, ${{ss.alpha}})`);
      sGrad.addColorStop(1, 'rgba(56, 189, 248, 0)');

      sCtx.beginPath();
      sCtx.moveTo(ss.x, ss.y);
      sCtx.lineTo(tailX, tailY);
      sCtx.strokeStyle = sGrad;
      sCtx.lineWidth = 2;
      sCtx.stroke();

      if (ss.alpha <= 0) shootingStars.splice(i, 1);
    }}

    // ขยับโลโก้ logo1.png ตามจังหวะเบส
    const scale = 1 + bassEnergy * 0.14;
    logoBackdrop.style.transform = `translate(-50%, -50%) scale(${{scale.toFixed(3)}})`;
    logoBackdrop.style.filter = `drop-shadow(0 0 ${{18 + bassEnergy * 45}}px rgba(56, 189, 248, ${{0.4 + bassEnergy * 0.5}}))`;

    requestAnimationFrame(renderSpace);
  }}
  renderSpace();

  // ==========================================
  // 2. Web Audio API + DSP Effects + Built-in Synth
  // ==========================================
  const audioEl = document.getElementById('audio-el');
  let audioCtx, analyser, sourceNode;
  let bassFilter, midFilter, trebleFilter, masterGain;
  let delayNode, delayFeedback, delayWet;
  let convolverNode, reverbWet;
  let isSynthMode = false;
  let synthTimer = null;
  let isPlaying = false;
  let megaBassOn = false;

  function initAudioEngine() {{
    if (audioCtx) return;
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AudioContext();

    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 256;
    analyser.smoothingTimeConstant = 0.78;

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

    // Echo / Delay
    delayNode = audioCtx.createDelay(1.0);
    delayNode.delayTime.value = 0.28;
    delayFeedback = audioCtx.createGain();
    delayFeedback.gain.value = 0.35;
    delayWet = audioCtx.createGain();
    delayWet.gain.value = 0;

    delayNode.connect(delayFeedback);
    delayFeedback.connect(delayNode);
    delayNode.connect(delayWet);

    // Space Reverb (Impulse Response)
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

    // Dry + Wet Routing
    trebleFilter.connect(masterGain);
    trebleFilter.connect(delayNode);
    trebleFilter.connect(convolverNode);
    delayWet.connect(masterGain);
    reverbWet.connect(masterGain);

    masterGain.connect(analyser);
    analyser.connect(audioCtx.destination);
  }}

  // ตัวสังเคราะห์ดนตรีอวกาศสำหรับทดสอบกราฟเสียงทันที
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

      // Kick Drum ทุกจังหวะ 0, 4, 8, 12
      if (step % 4 === 0) {{
        const kick = audioCtx.createOscillator();
        const kGain = audioCtx.createGain();
        kick.type = 'sine';
        kick.frequency.setValueAtTime(145, now);
        kick.frequency.exponentialRampToValueAtTime(36, now + 0.18);
        kGain.gain.setValueAtTime(0.95, now);
        kGain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
        kick.connect(kGain);
        kGain.connect(bassFilter);
        kick.start(now);
        kick.stop(now + 0.25);
      }}

      // Hi-hat จังหวะย่อย
      if (step % 2 === 1) {{
        const bufferSize = audioCtx.sampleRate * 0.05;
        const buffer = audioCtx.createBuffer(1, bufferSize, audioCtx.sampleRate);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < bufferSize; i++) data[i] = Math.random() * 2 - 1;
        const noise = audioCtx.createBufferSource();
        noise.buffer = buffer;
        const hp = audioCtx.createBiquadFilter();
        hp.type = 'highpass';
        hp.frequency.value = 7000;
        const nGain = audioCtx.createGain();
        nGain.gain.setValueAtTime(0.22, now);
        nGain.gain.exponentialRampToValueAtTime(0.001, now + 0.05);
        noise.connect(hp);
        hp.connect(nGain);
        nGain.connect(trebleFilter);
        noise.start(now);
      }}

      // Synth Arpeggio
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

  // ==========================================
  // 3. กราฟเสียง Spectrum Analyzer เด้งต่างระดับ
  // ==========================================
  const specCanvas = document.getElementById('spectrum-canvas');
  const ctx = specCanvas.getContext('2d');
  let vizMode = 'bars';
  let peakCaps = new Array(64).fill(0);

  function setVizMode(mode, btn) {{
    vizMode = mode;
    document.querySelectorAll('.viz-modes .chip-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }}

  function renderSpectrum() {{
    const rect = specCanvas.parentElement.getBoundingClientRect();
    if (specCanvas.width !== rect.width || specCanvas.height !== rect.height) {{
      specCanvas.width = rect.width;
      specCanvas.height = rect.height;
    }}

    const W = specCanvas.width;
    const H = specCanvas.height;
    ctx.clearRect(0, 0, W, H);

    // เส้นตารางวัดระดับ dB ด้านหลัง
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.1)';
    ctx.lineWidth = 1;
    for (let y = 25; y < H; y += 35) {{
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }}

    let freqData = new Uint8Array(128);
    if (analyser && isPlaying) {{
      analyser.getByteFrequencyData(freqData);
    }} else {{
      // คลื่นหายใจเบาๆ ตอนพักเพลง
      const t = Date.now() * 0.003;
      for (let i = 0; i < 64; i++) {{
        freqData[i] = Math.max(6, Math.sin(t + i * 0.25) * 14 + 16);
      }}
    }}

    // คำนวณพลังงานย่านเบส (0-6) เพื่อส่งไปขับดวงดาวและโลโก้
    let bassSum = 0;
    for (let i = 0; i < 6; i++) bassSum += freqData[i];
    bassEnergy = (bassSum / (6 * 255));

    const barCount = 52;
    const gap = 4;
    const barWidth = (W - gap * (barCount + 1)) / barCount;

    if (vizMode === 'bars') {{
      for (let i = 0; i < barCount; i++) {{
        const val = freqData[i] / 255;
        const barH = Math.max(6, val * (H - 36));
        const x = gap + i * (barWidth + gap);
        const y = H - barH - 18;

        // ไล่สีตามระดับความสูง (Cyan -> Purple -> Pink)
        const grad = ctx.createLinearGradient(0, H, 0, y);
        grad.addColorStop(0, '#0284c7');
        grad.addColorStop(0.55, '#a855f7');
        grad.addColorStop(1, '#f43f5e');

        ctx.fillStyle = grad;
        ctx.shadowColor = val > 0.65 ? '#ec4899' : '#38bdf8';
        ctx.shadowBlur = val * 16;

        // วาดแท่งแบบแบ่งปล้อง LED ชัดๆ
        const segHeight = 5;
        const segGap = 2;
        for (let sy = H - 18; sy > y; sy -= (segHeight + segGap)) {{
          ctx.fillRect(x, sy - segHeight, barWidth, segHeight);
        }}

        // ขีดยอด Peak Cap ที่ค่อยๆ ร่วงลง
        if (barH > peakCaps[i]) {{
          peakCaps[i] = barH;
        }} else {{
          peakCaps[i] = Math.max(0, peakCaps[i] - 2.4);
        }}
        ctx.shadowBlur = 0;
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(x, H - peakCaps[i] - 23, barWidth, 3);
      }}
    }} else if (vizMode === 'mirror') {{
      const midY = H / 2;
      for (let i = 0; i < barCount; i++) {{
        const val = freqData[i] / 255;
        const halfH = Math.max(4, val * (H * 0.44));
        const x = gap + i * (barWidth + gap);
        const grad = ctx.createLinearGradient(0, midY - halfH, 0, midY + halfH);
        grad.addColorStop(0, '#f472b6');
        grad.addColorStop(0.5, '#38bdf8');
        grad.addColorStop(1, '#a855f7');
        ctx.fillStyle = grad;
        ctx.fillRect(x, midY - halfH, barWidth, halfH * 2);
      }}
    }} else if (vizMode === 'wave') {{
      ctx.beginPath();
      for (let i = 0; i < barCount; i++) {{
        const val = freqData[i] / 255;
        const x = (i / (barCount - 1)) * W;
        const y = H - 24 - val * (H - 50);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }}
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 3.5;
      ctx.shadowColor = '#a855f7';
      ctx.shadowBlur = 14;
      ctx.stroke();
      ctx.shadowBlur = 0;
    }}

    // ป้ายบอกย่านความถี่ด้านล่าง
    ctx.fillStyle = 'rgba(148, 163, 184, 0.75)';
    ctx.font = '10px Orbitron, sans-serif';
    ctx.fillText('40Hz SUB', 10, H - 5);
    ctx.fillText('250Hz BASS', W * 0.24, H - 5);
    ctx.fillText('1kHz MID', W * 0.50, H - 5);
    ctx.fillText('8kHz HIGH', W * 0.78, H - 5);

    requestAnimationFrame(renderSpectrum);
  }}
  renderSpectrum();

  // ==========================================
  // 4. เชื่อมต่อปุ่มควบคุม DSP Effects
  // ==========================================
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
      btn.classList.remove('off');
      btn.textContent = '🔥 MEGA BASS: ON (+8dB)';
      bassFilter.gain.value = baseBass + 8;
    }} else {{
      btn.classList.add('off');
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
      vocal:     {{ b: -3, m: 6, t: 4, e: 0.05, r: 0.15, s: 1.0 }},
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

  // ==========================================
  // 5. Playlist & GitHub หน้าหลัก.py Parser
  // ==========================================
  let playlist = [
    {{ title: 'Cosmic Synth Demo (ทดสอบกราฟเสียง)', artist: 'Built-in Space Synth', url: '__SYNTH__' }},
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
      const item = document.createElement('div');
      item.className = 'track-item' + (idx === currentIndex ? ' active' : '');
      item.innerHTML = `
        <div style="overflow:hidden; padding-right:8px;">
          <div class="track-item-title">${{idx + 1}}. ${{tr.title}}</div>
          <div class="track-item-meta">${{tr.artist}}</div>
        </div>
        <span style="color:var(--cyan); font-size:0.85rem;">${{idx === currentIndex && isPlaying ? '🔊' : '▶'}}</span>
      `;
      item.onclick = () => playTrack(idx);
      box.appendChild(item);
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
      }}).catch(err => {{
        alert('ไม่สามารถเล่นลิงก์นี้ได้ (ตรวจสอบ CORS หรือรูปแบบลิงก์ไฟล์เสียง): ' + track.url);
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
      if (!audioEl.src) {{
        playTrack(currentIndex);
        return;
      }}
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

  function nextTrack() {{
    const next = (currentIndex + 1) % playlist.length;
    playTrack(next);
  }}

  function prevTrack() {{
    const prev = (currentIndex - 1 + playlist.length) % playlist.length;
    playTrack(prev);
  }}

  audioEl.addEventListener('ended', nextTrack);

  // Seek bar & Time formatting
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

  // ดึงเพลงจาก GitHub URL (หน้าหลัก.py) แบบสดๆ ในหน้าเว็บ
  async function fetchFromGithubUrl() {{
    const input = document.getElementById('gh-url-input').value.trim();
    if (!input) return;

    const rawUrl = input
      .replace('github.com', 'raw.githubusercontent.com')
      .replace('/blob/', '/');

    try {{
      const res = await fetch(rawUrl);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const codeText = await res.text();
      const baseUrl = rawUrl.substring(0, rawUrl.lastIndexOf('/') + 1);

      const urlRegex = /["']([^"']+\.(?:mp3|wav|ogg|m4a|flac)(?:\?[^"']*)?)["']/gi;
      let match;
      let added = 0;
      const seen = new Set(playlist.map(p => p.url));

      while ((match = urlRegex.exec(codeText)) !== null) {{
        let u = match[1];
        if (!u.startsWith('http')) {{
          u = new URL(u.replace(/^\.\//, ''), baseUrl).href;
        }}
        if (!seen.has(u)) {{
          seen.add(u);
          const name = decodeURIComponent(u.split('/').pop().split('?')[0]);
          playlist.push({{ title: name, artist: 'GitHub: หน้าหลัก.py', url: u }});
          added++;
        }}
      }}
      renderPlaylist();
      document.getElementById('source-badge').textContent = `ดึงเพิ่มสำเร็จ +${{added}} เพลง`;
    }} catch (err) {{
      alert('ไม่สามารถดึงไฟล์จาก GitHub ได้ ตรวจสอบว่าเป็น Public Repo หรือลิงก์ถูกต้อง: ' + err.message);
    }}
  }}

  // อัปโหลดไฟล์เพลงจากเครื่อง
  document.getElementById('local-audio-input').addEventListener('change', (e) => {{
    const files = Array.from(e.target.files);
    files.forEach(f => {{
      const blobUrl = URL.createObjectURL(f);
      playlist.push({{ title: f.name, artist: 'Local Audio File', url: blobUrl }});
    }});
    renderPlaylist();
  }});

  function loadBuiltInSynth() {{
    playlist.unshift({{ title: 'Cosmic Synth Demo', artist: 'Built-in Space Synth', url: '__SYNTH__' }});
    playTrack(0);
  }}

  renderPlaylist();
</script>
</body>
</html>
"""

components.html(html_code, height=860, scrolling=True)
