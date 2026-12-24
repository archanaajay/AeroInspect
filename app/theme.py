"""AeroInspect visual theme: deep-space blue, starfield, glass panels, neon accents."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

:root {
  --space-0: #030712; --space-1: #07112b; --glass: rgba(16, 32, 72, 0.55); --glass-strong: rgba(20, 42, 96, 0.72);
  --line: rgba(125, 211, 252, 0.18); --line-strong: rgba(125, 211, 252, 0.45);
  --cyan: #38bdf8; --blue: #3b82f6; --violet: #8b5cf6; --ink: #e6eeff; --muted: #94a8d6;
}

/* ---------- starfield + nebula background ---------- */
.stApp {
  background:
    radial-gradient(ellipse 60% 45% at 85% 5%, rgba(59,130,246,0.28), transparent 60%),
    radial-gradient(ellipse 50% 40% at 5% 95%, rgba(139,92,246,0.22), transparent 60%),
    radial-gradient(ellipse 40% 30% at 50% 50%, rgba(56,189,248,0.08), transparent 70%),
    linear-gradient(180deg, var(--space-1) 0%, var(--space-0) 100%) !important;
  color: var(--ink);
}
.stApp::before, .stApp::after {
  content: ""; position: fixed; inset: -50%; pointer-events: none; z-index: 0;
  background-image:
    radial-gradient(1px 1px at 20px 30px, #ffffff 50%, transparent 51%),
    radial-gradient(1px 1px at 120px 80px, #cfe8ff 50%, transparent 51%),
    radial-gradient(1.5px 1.5px at 200px 160px, #ffffff 50%, transparent 51%),
    radial-gradient(1px 1px at 300px 40px, #a5d8ff 50%, transparent 51%),
    radial-gradient(1px 1px at 380px 220px, #ffffff 50%, transparent 51%),
    radial-gradient(1.5px 1.5px at 60px 260px, #dbeafe 50%, transparent 51%);
  background-size: 420px 300px; opacity: 0.55; animation: drift 180s linear infinite;
}
.stApp::after { background-size: 650px 480px; opacity: 0.35; animation-duration: 300s; }
@keyframes drift { from { transform: translate3d(0,0,0); } to { transform: translate3d(-420px,-300px,0); } }
@media (prefers-reduced-motion: reduce) { .stApp::before, .stApp::after { animation: none; } }
[data-testid="stAppViewContainer"] > .main, [data-testid="stMain"], section.main { position: relative; z-index: 1; }
[data-testid="stHeader"] { background: transparent !important; }

/* ---------- type ---------- */
html, body, .stApp, p, label, li, input, textarea, button { font-family: 'Inter', system-ui, sans-serif !important; }
h1, h2, h3, h4 { font-family: 'Space Grotesk', 'Inter', sans-serif !important; letter-spacing: -0.01em; color: var(--ink) !important; }
.stApp p, .stApp li, .stApp label { color: var(--ink); }
.stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(8,20,52,0.92), rgba(4,10,28,0.95)) !important;
  border-right: 1px solid var(--line);
  backdrop-filter: blur(14px);
}

/* ---------- glass surfaces ---------- */
[data-testid="stExpander"], [data-testid="stFileUploaderDropzone"], [data-testid="stMetric"],
[data-testid="stDataFrame"], .stTextArea textarea, .stTextInput input, [data-baseweb="select"] > div {
  background: var(--glass) !important; border: 1px solid var(--line) !important;
  border-radius: 14px !important; backdrop-filter: blur(10px);
}
[data-testid="stExpander"]:hover, [data-testid="stFileUploaderDropzone"]:hover { border-color: var(--line-strong) !important; }
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--cyan) !important; box-shadow: 0 0 0 3px rgba(56,189,248,0.25) !important; }
[data-testid="stFileUploaderDropzone"] { border-style: dashed !important; }
[data-testid="stMetric"] { padding: 14px 16px !important; }
[data-testid="stMetricValue"] { font-family: 'Space Grotesk', sans-serif !important; color: var(--cyan) !important; }
[data-testid="stImage"] img { border-radius: 16px; border: 1px solid var(--line-strong); box-shadow: 0 0 40px rgba(56,189,248,0.15); }

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 999px !important; border: 1px solid var(--line-strong) !important;
  background: rgba(16,32,72,0.6) !important; color: var(--ink) !important; transition: all .2s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--cyan) !important; box-shadow: 0 0 18px rgba(56,189,248,0.35); }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {
  background: linear-gradient(90deg, var(--blue), var(--cyan)) !important; color: #02101f !important;
  font-weight: 600 !important; border: none !important; box-shadow: 0 0 24px rgba(56,189,248,0.45);
}
.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { box-shadow: 0 0 36px rgba(56,189,248,0.7); transform: translateY(-1px); }
.stButton > button:disabled { opacity: .45; box-shadow: none !important; }

/* ---------- sliders, radios, alerts ---------- */
[data-baseweb="slider"] [role="slider"] { background: var(--cyan) !important; box-shadow: 0 0 12px var(--cyan); }
[data-testid="stAlert"] { border-radius: 14px !important; backdrop-filter: blur(8px); }

/* ---------- hero ---------- */
.ai-hero { position: relative; padding: 26px 28px 22px; margin: -8px 0 22px; border-radius: 22px;
  background: linear-gradient(120deg, rgba(30,64,175,0.35), rgba(14,165,233,0.12) 55%, rgba(139,92,246,0.18));
  border: 1px solid var(--line-strong); overflow: hidden; }
.ai-hero::after { content: ""; position: absolute; right: -60px; top: -70px; width: 260px; height: 260px; border-radius: 50%;
  border: 1px dashed rgba(125,211,252,0.35); animation: spin 40s linear infinite; }
.ai-hero .orbit-dot { position: absolute; right: 60px; top: 20px; width: 10px; height: 10px; border-radius: 50%;
  background: var(--cyan); box-shadow: 0 0 18px 4px rgba(56,189,248,0.8); }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .ai-hero::after { animation: none; } }
.ai-eyebrow { font-family: 'Space Grotesk', sans-serif; font-size: 12px; letter-spacing: .22em; text-transform: uppercase; color: var(--cyan); }
.ai-title { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 40px; line-height: 1.1; margin: 6px 0 8px;
  background: linear-gradient(90deg, #ffffff, #7dd3fc 60%, #a78bfa); -webkit-background-clip: text; background-clip: text; color: transparent !important; -webkit-text-fill-color: transparent; }
.ai-sub { color: var(--muted); font-size: 15px; max-width: 760px; }
.ai-brand { display: flex; align-items: center; gap: 10px; margin: 4px 0 2px; }
.ai-brand .logo { width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; font-size: 20px;
  background: linear-gradient(135deg, var(--blue), var(--cyan)); box-shadow: 0 0 20px rgba(56,189,248,0.55); }
.ai-brand .name { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 22px; color: #fff; }
.ai-chip { display: inline-block; padding: 3px 10px; margin: 0 6px 6px 0; border-radius: 999px; font-size: 12px;
  border: 1px solid var(--line-strong); color: #bae6fd; background: rgba(56,189,248,0.08); }
.ai-pri { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.ai-pri.High { background: rgba(255,77,109,0.15); color: #ff8fa3; border: 1px solid rgba(255,77,109,0.5); }
.ai-pri.Medium { background: rgba(245,158,11,0.15); color: #fcd34d; border: 1px solid rgba(245,158,11,0.5); }
.ai-pri.Low { background: rgba(52,211,153,0.15); color: #6ee7b7; border: 1px solid rgba(52,211,153,0.5); }

/* ---------- findings table ---------- */
.ai-ftable { width: 100%; border-collapse: separate; border-spacing: 0 8px; font-size: 14px; }
.ai-ftable th { text-align: left; font-weight: 500; color: var(--muted); font-size: 12px; letter-spacing: .08em;
  text-transform: uppercase; padding: 0 12px; }
.ai-ftable td { white-space: nowrap; background: var(--glass); padding: 10px 12px; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.ai-ftable td:first-child { border-left: 1px solid var(--line); border-radius: 12px 0 0 12px; }
.ai-ftable td:last-child { border-right: 1px solid var(--line); border-radius: 0 12px 12px 0; }
.ai-num { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; font-weight: 600;
  font-family: 'Space Grotesk', sans-serif; color: #02101f; }
.ai-type { font-family: 'Space Grotesk', sans-serif; font-weight: 600; text-transform: capitalize; }
.ai-bar { position: relative; width: 110px; height: 6px; border-radius: 99px; background: rgba(148,168,214,0.18); display: inline-block; vertical-align: middle; margin-right: 8px; }
.ai-bar > span { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 99px; background: linear-gradient(90deg, var(--blue), var(--cyan)); box-shadow: 0 0 8px rgba(56,189,248,.6); }

/* ---------- radar sweep ---------- */
.ai-radar { position: relative; border-radius: 18px; overflow: hidden; border: 1px solid var(--line-strong);
  box-shadow: 0 0 50px rgba(56,189,248,0.25); }
.ai-radar img { display: block; width: 100% !important; max-width: 100% !important; height: 560px; object-fit: cover; filter: saturate(.6) brightness(.75); margin: 0 !important; }
.ai-radar .grid { position: absolute; inset: 0;
  background-image: linear-gradient(rgba(56,189,248,.12) 1px, transparent 1px), linear-gradient(90deg, rgba(56,189,248,.12) 1px, transparent 1px);
  background-size: 48px 48px; }
.ai-radar .rings { position: absolute; left: 50%; top: 50%; width: 140%; aspect-ratio: 1; transform: translate(-50%,-50%);
  border-radius: 50%; background: repeating-radial-gradient(circle, transparent 0 58px, rgba(56,189,248,.22) 59px 60px); }
.ai-radar .sweep { position: absolute; left: 50%; top: 50%; width: 160%; aspect-ratio: 1; transform: translate(-50%,-50%);
  border-radius: 50%; background: conic-gradient(from 0deg, rgba(56,189,248,0) 0deg, rgba(56,189,248,0) 300deg, rgba(56,189,248,.55) 358deg, rgba(255,255,255,.9) 360deg);
  animation: sweep 2.2s linear infinite; mix-blend-mode: screen; }
.ai-radar .scanline { position: absolute; left: 0; right: 0; height: 2px; background: linear-gradient(90deg, transparent, var(--cyan), transparent);
  box-shadow: 0 0 14px var(--cyan); animation: scan 1.8s ease-in-out infinite alternate; }
.ai-radar .label { position: absolute; left: 16px; bottom: 14px; font-family: 'Space Grotesk', sans-serif; letter-spacing: .2em;
  font-size: 12px; color: var(--cyan); text-transform: uppercase; background: rgba(3,7,18,.6); padding: 6px 12px; border-radius: 999px;
  border: 1px solid var(--line-strong); }
.ai-radar .label::before { content: ""; display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--cyan);
  margin-right: 8px; box-shadow: 0 0 10px var(--cyan); animation: blink 1s infinite; }
@keyframes sweep { to { transform: translate(-50%,-50%) rotate(360deg); } }
@keyframes scan { from { top: 4%; } to { top: 94%; } }
@keyframes blink { 50% { opacity: .2; } }
@keyframes fadein { from { opacity: 0; transform: scale(.985); filter: blur(4px); } to { opacity: 1; transform: none; filter: none; } }
[data-testid="stImage"] img { animation: fadein .9s ease-out; }
@media (prefers-reduced-motion: reduce) { .ai-radar .sweep, .ai-radar .scanline, .ai-radar .label::before, [data-testid="stImage"] img { animation: none; } }

/* ---------- report card ---------- */
.st-key-report-card { background: linear-gradient(180deg, rgba(14,30,70,.75), rgba(8,18,44,.85)); border: 1px solid var(--line-strong);
  border-radius: 18px; padding: 22px 26px 12px; box-shadow: 0 0 40px rgba(56,189,248,.12); }
.st-key-report-card h1 { font-size: 24px !important; background: linear-gradient(90deg, #fff, #7dd3fc); -webkit-background-clip: text;
  background-clip: text; -webkit-text-fill-color: transparent; padding-bottom: 6px; border-bottom: 1px solid var(--line); }
.st-key-report-card h2 { font-size: 17px !important; color: #bae6fd !important; margin-top: 18px !important; }
.st-key-report-card table { width: 100%; border-collapse: collapse; }
.st-key-report-card th { background: rgba(56,189,248,.12); color: #bae6fd; }
.st-key-report-card td, .st-key-report-card th { border: 1px solid var(--line) !important; padding: 6px 10px !important; }
.st-key-report-card hr { border-color: var(--line); }
.st-key-report-card em { color: var(--muted); }
</style>
"""


PRI_COLOR = {'High': '#ff4d6d', 'Medium': '#f59e0b', 'Low': '#34d399'}
CLS_COLOR = {'crack': '#ff4d6d', 'dent': '#38bdf8', 'corrosion': '#f59e0b'}


def findings_table(findings, num_key='id'):
    """Neon findings list. Values come from the detector (fixed class names and numbers), escaped anyway."""
    import html as _h
    rows = []
    for f in findings:
        n = f[num_key]; cls = _h.escape(str(f['cls'])); pri = _h.escape(str(f['priority']))
        pct = max(0, min(100, round(float(f['conf']) * 100)))
        rows.append(f"""<tr><td><span class="ai-num" style="background:{CLS_COLOR.get(f['cls'], '#38bdf8')}">{int(n)}</span></td>
          <td class="ai-type">{cls}</td>
          <td><span class="ai-bar"><span style="width:{pct}%"></span></span>{float(f['conf']):.2f}</td>
          <td>{float(f['area_pct']):.2f}%</td><td><span class="ai-pri {pri}">{pri}</span></td></tr>""")
    st.markdown('<table class="ai-ftable"><thead><tr><th>#</th><th>Type</th><th>Confidence</th><th>Size</th>'
                '<th>Priority</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>', unsafe_allow_html=True)


def radar(img, label='Scanning surface'):
    """Radar-sweep overlay shown while the photo is analysed. Returns the placeholder so it can be cleared."""
    import base64, io as _io
    im = img.convert('RGB').copy(); im.thumbnail((1100, 1100))
    buf = _io.BytesIO(); im.save(buf, format='JPEG', quality=80)
    b64 = base64.b64encode(buf.getvalue()).decode()
    ph = st.empty()
    ph.markdown(f"""<div class="ai-radar"><img src="data:image/jpeg;base64,{b64}" alt="Photo being scanned">
      <div class="grid"></div><div class="rings"></div><div class="sweep"></div><div class="scanline"></div>
      <div class="label">{label}</div></div>""", unsafe_allow_html=True)
    return ph


def apply():
    st.markdown(CSS, unsafe_allow_html=True)   # static CSS only, never user content


def hero(eyebrow, title, subtitle, chips=()):
    chip_html = ''.join(f'<span class="ai-chip">{c}</span>' for c in chips)
    st.markdown(f"""<div class="ai-hero"><span class="orbit-dot"></span>
      <div class="ai-eyebrow">{eyebrow}</div><div class="ai-title">{title}</div>
      <div class="ai-sub">{subtitle}</div><div style="margin-top:12px">{chip_html}</div></div>""",
                unsafe_allow_html=True)


def brand():
    st.sidebar.markdown("""<div class="ai-brand"><div class="logo">✈</div><div class="name">AeroInspect</div></div>""",
                        unsafe_allow_html=True)


CONFIG_TOML = """[theme]
base = "dark"
primaryColor = "#38bdf8"
backgroundColor = "#050b1f"
secondaryBackgroundColor = "#0b1736"
textColor = "#e6eeff"

[browser]
gatherUsageStats = false
"""
