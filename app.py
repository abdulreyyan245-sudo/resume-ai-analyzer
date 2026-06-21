import streamlit as st
import anthropic
import os, io, json, math, random

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv optional

try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ── Config ────────────────────────────────────────────────────────────────────
DEMO_API_KEY   = os.getenv("DEMO_API_KEY", "")
DEMO_MAX_TRIES = 3

st.set_page_config(
    page_title="ResumeAI Pro",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state ─────────────────────────────────────────────────────────────
for k, v in {
    "demo_uses_left": DEMO_MAX_TRIES,
    "user_api_key":   "",
    "resume_text":    "",
    "job_target":     "",
    "analysis":       None,
    "rewritten":      None,
    "run_diag":       False,
    "run_rewrite":    False,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_active_key():
    uk = st.session_state.get("user_api_key", "").strip()
    if uk:
        return uk, "user"
    if DEMO_API_KEY:
        return DEMO_API_KEY, "demo"
    return "", "none"

def ai_available():
    key, src = get_active_key()
    if src == "user": return True
    if src == "demo": return st.session_state["demo_uses_left"] > 0
    return False

def consume_try():
    _, src = get_active_key()
    if src == "demo" and st.session_state["demo_uses_left"] > 0:
        st.session_state["demo_uses_left"] -= 1

# ─────────────────────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; }

html, body, [data-testid="stAppViewContainer"] {
    background: #060610 !important;
    color: #e2e2f0 !important;
    font-family: 'Inter', sans-serif !important;
}

/* Animated gradient background */
[data-testid="stAppViewContainer"]::before {
    content: '';
    position: fixed; inset: 0; z-index: 0;
    background:
        radial-gradient(ellipse 70% 50% at 15% 5%,  rgba(99,102,241,.22) 0%, transparent 55%),
        radial-gradient(ellipse 50% 60% at 85% 15%, rgba(168,85,247,.16) 0%, transparent 55%),
        radial-gradient(ellipse 80% 40% at 50% 95%, rgba(6,182,212,.12)  0%, transparent 55%),
        #060610;
    animation: bgPulse 12s ease-in-out infinite alternate;
    pointer-events: none;
}
@keyframes bgPulse {
    0%  { opacity: 1; }
    100%{ opacity: .7; }
}

/* Subtle grid */
[data-testid="stAppViewContainer"]::after {
    content: '';
    position: fixed; inset: 0; z-index: 0;
    background-image:
        linear-gradient(rgba(99,102,241,.05) 1px, transparent 1px),
        linear-gradient(90deg, rgba(99,102,241,.05) 1px, transparent 1px);
    background-size: 52px 52px;
    pointer-events: none;
}

[data-testid="stMainBlockContainer"],
section[data-testid="stSidebar"],
[data-testid="stHeader"] { position: relative; z-index: 2; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: rgba(6,6,18,.92) !important;
    border-right: 1px solid rgba(99,102,241,.18) !important;
    backdrop-filter: blur(28px) !important;
}
section[data-testid="stSidebar"] * { color: #e2e2f0 !important; }
section[data-testid="stSidebar"] label { color: rgba(226,226,240,.6) !important; font-size: .8rem !important; }

/* ── Cards ── */
.card {
    background: rgba(12,12,28,.8);
    border: 1px solid rgba(99,102,241,.2);
    border-radius: 18px;
    padding: 26px 28px;
    margin-bottom: 18px;
    backdrop-filter: blur(18px);
    box-shadow: 0 4px 24px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.04);
    transition: border-color .25s, box-shadow .25s, transform .25s;
}
.card:hover {
    border-color: rgba(99,102,241,.42);
    box-shadow: 0 8px 36px rgba(0,0,0,.45), 0 0 30px rgba(99,102,241,.07), inset 0 1px 0 rgba(255,255,255,.06);
    transform: translateY(-2px);
}
.card-accent { border-color: rgba(6,182,212,.3) !important; }

/* ── Hero ── */
.hero {
    text-align: center;
    padding: 52px 16px 36px;
}
.badge {
    display: inline-flex; align-items: center; gap: 7px;
    background: rgba(99,102,241,.12);
    border: 1px solid rgba(99,102,241,.28);
    color: #a5b4fc;
    font-size: 11px; font-weight: 600;
    letter-spacing: .12em; text-transform: uppercase;
    padding: 5px 15px; border-radius: 999px; margin-bottom: 22px;
}
.badge-dot {
    width: 6px; height: 6px;
    background: #6366f1;
    border-radius: 50%;
    animation: pulse 2s ease-in-out infinite;
}
@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.4;transform:scale(.8)} }

.hero-title {
    font-size: clamp(2.2rem, 5.5vw, 4rem);
    font-weight: 800;
    line-height: 1.1;
    letter-spacing: -.03em;
    background: linear-gradient(135deg, #fff 0%, #c7d2fe 40%, #7c3aed 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
    margin-bottom: 14px;
}
.hero-sub {
    font-size: 1rem;
    color: rgba(226,226,240,.48);
    max-width: 480px; margin: 0 auto 30px;
    font-weight: 400; line-height: 1.65;
}

/* ── Steps banner ── */
.steps {
    display: flex; justify-content: center; gap: 0;
    margin: 0 auto 40px; max-width: 640px;
    background: rgba(12,12,28,.7);
    border: 1px solid rgba(99,102,241,.15);
    border-radius: 14px; overflow: hidden;
}
.step {
    flex: 1; padding: 14px 12px; text-align: center;
    border-right: 1px solid rgba(99,102,241,.1);
    position: relative;
}
.step:last-child { border-right: none; }
.step-num {
    font-size: 10px; font-weight: 700;
    color: #6366f1; letter-spacing: .1em;
    text-transform: uppercase; display: block; margin-bottom: 3px;
}
.step-txt { font-size: .78rem; color: rgba(226,226,240,.55); font-weight: 500; }

/* ── Section labels ── */
.lbl { font-size: 10px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #6366f1; margin-bottom: 8px; }
.ttl { font-size: 1.2rem; font-weight: 700; color: #fff; margin-bottom: 4px; }
.sub { font-size: .82rem; color: rgba(226,226,240,.42); margin-bottom: 16px; line-height: 1.5; }

/* ── Upload area ── */
[data-testid="stFileUploader"] {
    border: 2px dashed rgba(99,102,241,.28) !important;
    border-radius: 14px !important;
    background: rgba(12,12,28,.6) !important;
    transition: border-color .25s !important;
}
[data-testid="stFileUploader"]:hover { border-color: rgba(99,102,241,.55) !important; }

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%) !important;
    color: #fff !important; border: none !important;
    border-radius: 12px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important; font-size: .9rem !important;
    padding: 13px 24px !important; letter-spacing: .01em !important;
    box-shadow: 0 4px 18px rgba(99,102,241,.38), 0 0 0 1px rgba(99,102,241,.18) !important;
    transition: all .22s !important; width: 100% !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #5b52f0 0%, #8b44f7 100%) !important;
    box-shadow: 0 6px 28px rgba(99,102,241,.55), 0 0 0 1px rgba(99,102,241,.32) !important;
    transform: translateY(-1px) !important;
}
.stButton > button:disabled {
    background: rgba(99,102,241,.12) !important;
    color: rgba(226,226,240,.25) !important;
    box-shadow: none !important; cursor: not-allowed !important;
    transform: none !important;
}

/* ── Inputs ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: rgba(12,12,28,.85) !important;
    border: 1px solid rgba(99,102,241,.22) !important;
    border-radius: 11px !important;
    color: #e2e2f0 !important;
    font-family: 'Inter', sans-serif !important;
    transition: border-color .2s, box-shadow .2s !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: rgba(99,102,241,.52) !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,.1) !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(12,12,28,.7) !important;
    border-radius: 10px !important; gap: 4px !important; padding: 4px !important;
    border: 1px solid rgba(99,102,241,.15) !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: rgba(226,226,240,.45) !important;
    border-radius: 8px !important; font-weight: 500 !important; font-size: .85rem !important;
    padding: 8px 18px !important;
}
.stTabs [aria-selected="true"] {
    background: rgba(99,102,241,.25) !important; color: #a5b4fc !important;
}

/* ── Score ring ── */
.ring-wrap { display:flex; align-items:center; gap:28px; flex-wrap:wrap; }
.ring-svg-wrap { position:relative; width:108px; height:108px; flex-shrink:0; }
.ring-center {
    position:absolute; inset:0; display:flex;
    flex-direction:column; align-items:center; justify-content:center;
}
.ring-num { font-size:1.85rem; font-weight:800; line-height:1; }
.ring-lbl { font-size:.6rem; color:rgba(226,226,240,.35); text-transform:uppercase; letter-spacing:.08em; }

/* ── Skill pills ── */
.pill-row { display:flex; flex-wrap:wrap; gap:7px; margin:8px 0; }
.pill { padding:4px 13px; border-radius:999px; font-size:.78rem; font-weight:500; border:1px solid; }
.p-g { background:rgba(16,185,129,.1);  border-color:rgba(16,185,129,.28); color:#6ee7b7; }
.p-y { background:rgba(245,158,11,.1);  border-color:rgba(245,158,11,.25); color:#fcd34d; }
.p-r { background:rgba(239,68,68,.1);   border-color:rgba(239,68,68,.24);  color:#fca5a5; }
.p-b { background:rgba(99,102,241,.1);  border-color:rgba(99,102,241,.28); color:#a5b4fc; }

/* ── Issue rows ── */
.issue { display:flex; align-items:flex-start; gap:13px; padding:13px 0; border-bottom:1px solid rgba(255,255,255,.04); }
.issue:last-child { border-bottom:none; }
.i-icon { width:30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:.95rem;flex-shrink:0; }
.i-crit { background:rgba(239,68,68,.15); }
.i-warn { background:rgba(245,158,11,.15); }
.i-info { background:rgba(99,102,241,.15); }
.i-title { font-size:.88rem; font-weight:600; color:#fff; margin-bottom:2px; }
.i-desc  { font-size:.8rem; color:rgba(226,226,240,.42); line-height:1.5; }

/* ── Progress bars ── */
.bar-row { margin-bottom:13px; }
.bar-top  { display:flex; justify-content:space-between; font-size:.8rem; margin-bottom:5px; }
.bar-label{ color:rgba(226,226,240,.65); }
.bar-val  { font-weight:600; }
.bar-bg   { height:5px; background:rgba(99,102,241,.1); border-radius:99px; overflow:hidden; }
.bar-fill { height:100%; border-radius:99px; transition:width 1.2s cubic-bezier(.4,0,.2,1); }

/* ── Rewrite output ── */
.rewrite-out {
    background: rgba(6,182,212,.04);
    border: 1px solid rgba(6,182,212,.18);
    border-radius: 13px; padding: 22px;
    font-family: 'JetBrains Mono', monospace;
    font-size: .8rem; line-height: 1.78; color: #cffafe;
    white-space: pre-wrap; word-break: break-word;
    max-height: 500px; overflow-y: auto;
}

/* ── Status chips ── */
.chip-ok   { display:inline-block; background:rgba(16,185,129,.12); border:1px solid rgba(16,185,129,.28); color:#6ee7b7; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:600; }
.chip-warn { display:inline-block; background:rgba(245,158,11,.12); border:1px solid rgba(245,158,11,.28); color:#fcd34d; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:600; }
.chip-off  { display:inline-block; background:rgba(239,68,68,.1);   border:1px solid rgba(239,68,68,.25);  color:#fca5a5; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:600; }

hr { border:none; border-top:1px solid rgba(99,102,241,.1) !important; margin:18px 0 !important; }
::-webkit-scrollbar { width:5px; }
::-webkit-scrollbar-track { background:transparent; }
::-webkit-scrollbar-thumb { background:rgba(99,102,241,.28); border-radius:99px; }
</style>
""", unsafe_allow_html=True)

# ── Floating particle canvas ───────────────────────────────────────────────────
st.markdown("""
<canvas id="pc" style="position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:0;"></canvas>
<script>
(function(){
  var c=document.getElementById('pc');
  if(!c)return;
  var x=c.getContext('2d'),W,H;
  var pts=Array.from({length:50},function(){
    return{x:Math.random(),y:Math.random(),
           vx:(Math.random()-.5)*.0006,vy:(Math.random()-.5)*.0006,
           r:Math.random()*3+1,op:Math.random()*.3+.07};
  });
  function resize(){W=c.width=window.innerWidth;H=c.height=window.innerHeight;}
  resize(); window.addEventListener('resize',resize);
  function draw(){
    x.clearRect(0,0,W,H);
    pts.forEach(function(p){
      p.x+=p.vx; p.y+=p.vy;
      if(p.x<0)p.x=1; if(p.x>1)p.x=0;
      if(p.y<0)p.y=1; if(p.y>1)p.y=0;
      x.beginPath(); x.arc(p.x*W,p.y*H,p.r,0,Math.PI*2);
      x.fillStyle='rgba(99,102,241,'+p.op+')'; x.fill();
    });
    for(var i=0;i<pts.length;i++){for(var j=i+1;j<pts.length;j++){
      var dx=(pts[i].x-pts[j].x)*W,dy=(pts[i].y-pts[j].y)*H;
      var d=Math.sqrt(dx*dx+dy*dy);
      if(d<110){x.beginPath();x.moveTo(pts[i].x*W,pts[i].y*H);
        x.lineTo(pts[j].x*W,pts[j].y*H);
        x.strokeStyle='rgba(99,102,241,'+(0.1*(1-d/110))+')';
        x.lineWidth=.5;x.stroke();}
    }}
    requestAnimationFrame(draw);
  }
  draw();
})();
</script>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding:6px 0 22px'>
      <div style='font-size:1.25rem;font-weight:800;background:linear-gradient(135deg,#fff,#a5b4fc);
        -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;letter-spacing:-.02em;'>
        ⚡ ResumeAI Pro
      </div>
      <div style='font-size:.72rem;color:rgba(226,226,240,.3);letter-spacing:.09em;text-transform:uppercase;margin-top:3px;'>
        Powered by Claude AI
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    key, src = get_active_key()
    uses = st.session_state["demo_uses_left"]

    if src == "user":
        st.markdown('<span class="chip-ok">✓ Your Key — Unlimited</span>', unsafe_allow_html=True)
    elif src == "demo" and uses > 0:
        st.markdown(f'<span class="chip-warn">◈ Demo — {uses} free try{"" if uses==1 else "s"} left</span>', unsafe_allow_html=True)
    elif src == "demo" and uses == 0:
        st.markdown('<span class="chip-off">✕ Demo limit reached</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="chip-off">✕ No API key configured</span>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("**🔑 Your Anthropic API Key**")
    st.markdown('<div style="font-size:.75rem;color:rgba(226,226,240,.35);margin-bottom:6px;">For unlimited use — never stored</div>', unsafe_allow_html=True)
    user_key = st.text_input("key", value=st.session_state["user_api_key"],
                              type="password", placeholder="sk-ant-...", label_visibility="collapsed")
    if user_key != st.session_state["user_api_key"]:
        st.session_state["user_api_key"] = user_key
        st.rerun()

    if not st.session_state["user_api_key"]:
        st.markdown(
            '<a href="https://console.anthropic.com" target="_blank" '
            'style="font-size:.75rem;color:#a5b4fc;text-decoration:none;">→ Get free key at console.anthropic.com</a>',
            unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style='font-size:.78rem;color:rgba(226,226,240,.38);line-height:1.9;'>
    <b style='color:rgba(226,226,240,.65);font-size:.8rem;'>How to use</b><br>
    <span style='color:#6366f1;'>①</span> Upload CV or paste text<br>
    <span style='color:#6366f1;'>②</span> Add target job role<br>
    <span style='color:#6366f1;'>③</span> Click AI Diagnostic<br>
    <span style='color:#6366f1;'>④</span> Click AI Rewrite<br>
    <span style='color:#6366f1;'>⑤</span> Copy improved resume
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div style="font-size:.68rem;color:rgba(226,226,240,.18);text-align:center;">ResumeAI Pro v2.1 · Claude claude-sonnet-4-6</div>',
                unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <div class="badge"><span class="badge-dot"></span>AI-Powered Resume Intelligence</div>
  <h1 class="hero-title">Land Your Dream Job<br>with AI-Optimized Resume</h1>
  <p class="hero-sub">
    Upload your CV, get an instant score, identify every weakness,
    and receive a fully rewritten resume — ATS-ready in seconds.
  </p>
  <div class="steps">
    <div class="step"><span class="step-num">Step 01</span><span class="step-txt">Upload CV</span></div>
    <div class="step"><span class="step-num">Step 02</span><span class="step-txt">Set Target Role</span></div>
    <div class="step"><span class="step-num">Step 03</span><span class="step-txt">AI Analyze</span></div>
    <div class="step"><span class="step-num">Step 04</span><span class="step-txt">AI Rewrite</span></div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# MAIN LAYOUT
# ─────────────────────────────────────────────────────────────────────────────
col_l, col_r = st.columns([1, 1.2], gap="large")

# ══════════════════════════════════════════════════════════════════════════════
# LEFT — Input Panel
# ══════════════════════════════════════════════════════════════════════════════
with col_l:

    # ── Upload card ──────────────────────────────────────────────────────────
    st.markdown("""
    <div class="card">
      <div class="lbl">Step 01</div>
      <div class="ttl">📄 Upload Your Resume / CV</div>
      <div class="sub">PDF upload or paste plain text — both work perfectly</div>
    </div>
    """, unsafe_allow_html=True)

    tab_pdf, tab_txt = st.tabs(["📎 Upload PDF", "✏️ Paste Text"])

    with tab_pdf:
        st.markdown("<br>", unsafe_allow_html=True)
        if PDF_SUPPORT:
            uploaded_file = st.file_uploader(
                "Drag & drop your PDF resume here, or click to browse",
                type=["pdf"],
                help="Supported: PDF files up to 10MB"
            )
            if uploaded_file is not None:
                try:
                    reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
                    extracted = "\n".join(p.extract_text() or "" for p in reader.pages)
                    if extracted.strip():
                        st.session_state["resume_text"] = extracted
                        st.success(f"✅ PDF loaded — {len(reader.pages)} page(s), {len(extracted):,} characters extracted")
                    else:
                        st.warning("⚠️ No text found in PDF. Try the 'Paste Text' tab instead.")
                except Exception as e:
                    st.error(f"❌ PDF error: {e}")
        else:
            st.info("📦 Install PyPDF2 for PDF upload: `pip install PyPDF2`")

    with tab_txt:
        st.markdown("<br>", unsafe_allow_html=True)
        pasted = st.text_area(
            "Paste your full resume text here",
            value=st.session_state.get("resume_text", ""),
            height=260,
            placeholder="JOHN DOE\njohn@email.com | +1 234 567 8900\n\nEXPERIENCE\n...\n\nEDUCATION\n...\n\nSKILLS\n...",
        )
        if pasted != st.session_state.get("resume_text", ""):
            st.session_state["resume_text"] = pasted

    # ── Resume preview ────────────────────────────────────────────────────────
    txt = st.session_state.get("resume_text", "")
    if txt.strip():
        wc = len(txt.split())
        st.markdown(f"""
        <div style='background:rgba(16,185,129,.06);border:1px solid rgba(16,185,129,.2);
                    border-radius:10px;padding:10px 16px;font-size:.8rem;
                    color:#6ee7b7;margin:8px 0 16px;'>
            ✓ Resume loaded &nbsp;·&nbsp; {wc} words &nbsp;·&nbsp; {len(txt):,} characters
        </div>
        """, unsafe_allow_html=True)

    # ── Target role card ──────────────────────────────────────────────────────
    st.markdown("""
    <div class="card" style="margin-top:8px;">
      <div class="lbl">Step 02</div>
      <div class="ttl">🎯 Target Job Role</div>
      <div class="sub">Helps AI tailor the analysis and rewrite to your goal</div>
    </div>
    """, unsafe_allow_html=True)

    job = st.text_input(
        "target",
        value=st.session_state.get("job_target", ""),
        placeholder="e.g. Software Engineer at Google   /   Marketing Manager at startup   /   Data Scientist",
        label_visibility="collapsed",
    )
    if job != st.session_state.get("job_target", ""):
        st.session_state["job_target"] = job

    # ── Action buttons card ───────────────────────────────────────────────────
    st.markdown("""
    <div class="card" style="margin-top:8px;">
      <div class="lbl">Step 03</div>
      <div class="ttl">🔍 AI Diagnostic</div>
      <div class="sub">Score your resume, find all issues, get skill gaps — in one click</div>
    </div>
    """, unsafe_allow_html=True)

    has_resume = bool(txt.strip())
    has_ai     = ai_available()

    if st.button(
        "🔍 Run AI Diagnostic" if has_ai else "🔍 AI Diagnostic (add key in sidebar)",
        disabled=not (has_resume and has_ai),
        key="btn_diag"
    ):
        st.session_state["run_diag"] = True

    if not has_resume:
        st.markdown('<div style="font-size:.78rem;color:rgba(226,226,240,.3);margin-top:6px;">→ Upload or paste your resume above first</div>', unsafe_allow_html=True)
    elif not has_ai:
        if st.session_state["demo_uses_left"] == 0:
            st.markdown('<div style="font-size:.78rem;color:#fca5a5;margin-top:6px;">Free tries used up — add your API key in the sidebar</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div style="font-size:.78rem;color:rgba(226,226,240,.3);margin-top:6px;">No API key configured — contact admin or add your key</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# RIGHT — Results Panel
# ══════════════════════════════════════════════════════════════════════════════
with col_r:
    analysis  = st.session_state.get("analysis")
    rewritten = st.session_state.get("rewritten")

    if not analysis:
        # Empty state
        st.markdown(f"""
        <div class="card" style="text-align:center;padding:64px 28px;">
          <div style="font-size:2.8rem;margin-bottom:18px;">{"⚡" if has_resume else "📋"}</div>
          <div style="font-size:1.1rem;font-weight:700;color:#fff;margin-bottom:10px;">
            {"Resume Loaded — Ready to Analyze!" if has_resume else "Your Results Appear Here"}
          </div>
          <div style="font-size:.85rem;color:rgba(226,226,240,.35);line-height:1.7;max-width:320px;margin:0 auto;">
            {"Click <b style='color:#a5b4fc;'>Run AI Diagnostic</b> on the left to get your score, skill gaps, and improvement plan." if has_resume else "Upload your resume on the left, then click <b style='color:#a5b4fc;'>Run AI Diagnostic</b> to see your full analysis."}
          </div>
        </div>
        """, unsafe_allow_html=True)

    else:
        # ── Score ring ────────────────────────────────────────────────────────
        score = analysis.get("overall_score", 0)
        R     = 45
        circ  = 2 * math.pi * R
        fill  = circ * score / 100
        ring_color = "#6ee7b7" if score >= 70 else "#fcd34d" if score >= 45 else "#f87171"

        st.markdown(f"""
        <div class="card card-accent">
          <div class="lbl">Overall Score</div>
          <div class="ring-wrap">
            <div class="ring-svg-wrap">
              <svg width="108" height="108" viewBox="0 0 108 108">
                <circle cx="54" cy="54" r="{R}" fill="none"
                  stroke="rgba(99,102,241,.12)" stroke-width="9"/>
                <circle cx="54" cy="54" r="{R}" fill="none"
                  stroke="{ring_color}" stroke-width="9"
                  stroke-linecap="round"
                  stroke-dasharray="{fill:.1f} {circ:.1f}"
                  stroke-dashoffset="{circ * 0.25:.1f}"
                  transform="rotate(-90 54 54)"/>
              </svg>
              <div class="ring-center">
                <span class="ring-num" style="color:{ring_color}">{score}</span>
                <span class="ring-lbl">/ 100</span>
              </div>
            </div>
            <div style="flex:1;">
              <div style="font-size:1.05rem;font-weight:700;color:#fff;margin-bottom:8px;">
                {analysis.get("headline","Resume Analysis Complete")}
              </div>
              <div style="font-size:.83rem;color:rgba(226,226,240,.48);line-height:1.65;">
                {analysis.get("summary","")}
              </div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Sub-scores ────────────────────────────────────────────────────────
        sub = analysis.get("sub_scores", {})
        if sub:
            bars_html = ""
            for label, val in sub.items():
                v = min(max(int(val), 0), 100)
                c = "#6ee7b7" if v >= 70 else "#fcd34d" if v >= 45 else "#f87171"
                bars_html += f"""
                <div class="bar-row">
                  <div class="bar-top">
                    <span class="bar-label">{label}</span>
                    <span class="bar-val" style="color:{c}">{v}</span>
                  </div>
                  <div class="bar-bg">
                    <div class="bar-fill" style="width:{v}%;background:{c};"></div>
                  </div>
                </div>"""
            st.markdown(f"""
            <div class="card">
              <div class="lbl">Score Breakdown</div>
              <div class="ttl">5-Dimension Analysis</div>
              <div style="margin-top:14px;">{bars_html}</div>
            </div>
            """, unsafe_allow_html=True)

        # ── Skills ────────────────────────────────────────────────────────────
        skills = analysis.get("skills", {})
        if skills:
            parts = ""
            if skills.get("strong"):
                parts += '<div style="font-size:.75rem;color:rgba(226,226,240,.38);margin:10px 0 5px;">✦ Strong Skills</div>'
                parts += '<div class="pill-row">' + "".join(f'<span class="pill p-g">{s}</span>' for s in skills["strong"]) + '</div>'
            if skills.get("improve"):
                parts += '<div style="font-size:.75rem;color:rgba(226,226,240,.38);margin:10px 0 5px;">◈ Needs Improvement</div>'
                parts += '<div class="pill-row">' + "".join(f'<span class="pill p-y">{s}</span>' for s in skills["improve"]) + '</div>'
            if skills.get("missing"):
                parts += '<div style="font-size:.75rem;color:rgba(226,226,240,.38);margin:10px 0 5px;">✕ Missing / Add These</div>'
                parts += '<div class="pill-row">' + "".join(f'<span class="pill p-r">{s}</span>' for s in skills["missing"]) + '</div>'
            st.markdown(f"""
            <div class="card">
              <div class="lbl">Skill Analysis</div>
              <div class="ttl">Your Skill Profile</div>
              {parts}
            </div>
            """, unsafe_allow_html=True)

        # ── Issues ────────────────────────────────────────────────────────────
        issues = analysis.get("issues", [])
        if issues:
            imap = {"critical": ("🔴","i-crit"), "warning": ("🟡","i-warn"), "info": ("🔵","i-info")}
            rows = ""
            for iss in issues:
                ic, cls = imap.get(iss.get("severity","info"), ("🔵","i-info"))
                rows += f"""
                <div class="issue">
                  <div class="i-icon {cls}">{ic}</div>
                  <div>
                    <div class="i-title">{iss.get("title","")}</div>
                    <div class="i-desc">{iss.get("description","")}</div>
                  </div>
                </div>"""
            st.markdown(f"""
            <div class="card">
              <div class="lbl">Findings — {len(issues)} issues</div>
              <div class="ttl">Issues to Fix</div>
              <div style="margin-top:12px;">{rows}</div>
            </div>
            """, unsafe_allow_html=True)

        # ── AI Rewrite section ────────────────────────────────────────────────
        st.markdown("""
        <div class="card">
          <div class="lbl">Step 04</div>
          <div class="ttl">✨ AI Rewrite</div>
          <div class="sub">Fix every issue automatically — full ATS-optimized resume in seconds</div>
        </div>
        """, unsafe_allow_html=True)

        ai_ok2 = ai_available()
        do_rewrite = st.button(
            "✨ Rewrite My Resume with AI" if ai_ok2 else "✨ AI Rewrite (add key in sidebar)",
            disabled=not ai_ok2,
            key="btn_rewrite_main"
        )
        if not ai_ok2:
            st.markdown('<div style="font-size:.78rem;color:#fca5a5;margin-top:6px;">Free tries used — add your Anthropic API key in the sidebar for unlimited rewrites</div>', unsafe_allow_html=True)

        if rewritten:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="lbl" style="margin-bottom:10px;">✅ Improved Resume — Ready to Copy</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="rewrite-out">{rewritten}</div>', unsafe_allow_html=True)
            st.code(rewritten, language=None)
            st.success("✅ Copy the text above and paste into your Word/Google Doc!")

        # ── Handle rewrite click ──────────────────────────────────────────────
        if do_rewrite:
            active_key, _ = get_active_key()
            resume        = st.session_state["resume_text"]
            job_t         = st.session_state.get("job_target","")
            iss_lines     = "\n".join(
                f"- [{i.get('severity','').upper()}] {i.get('title','')}: {i.get('description','')}"
                for i in issues
            )
            prompt = f"""You are a senior resume writer and career coach.

Rewrite the resume below to be ATS-optimized, professional, and highly impactful.

{"TARGET ROLE: " + job_t if job_t else ""}

{"ISSUES TO FIX:\n" + iss_lines if iss_lines else ""}

RULES:
- Keep all real facts (names, dates, companies, education) — never invent fake details
- Add strong action verbs (Led, Built, Increased, Achieved, Designed, etc.)
- Quantify every achievement with realistic numbers if missing (e.g. "Improved X by ~20%")
- ATS-friendly: use standard section headings (Experience, Education, Skills, Summary)
- Clean plain text formatting — no markdown symbols
- Professional Summary section at top (3-4 sentences)
- Return ONLY the improved resume. No commentary. No labels. No explanation.

ORIGINAL RESUME:
{resume[:6000]}"""

            with st.spinner("✨ AI is rewriting your resume…"):
                try:
                    client = anthropic.Anthropic(api_key=active_key)
                    msg = client.messages.create(
                        model="claude-sonnet-4-6",
                        max_tokens=2500,
                        messages=[{"role": "user", "content": prompt}],
                    )
                    st.session_state["rewritten"] = msg.content[0].text.strip()
                    consume_try()
                    st.rerun()
                except anthropic.AuthenticationError:
                    st.error("❌ Invalid API key — check your key in the sidebar.")
                except Exception as e:
                    st.error(f"❌ Error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# DIAGNOSTIC HANDLER  (runs after layout so btn is always defined)
# ─────────────────────────────────────────────────────────────────────────────
if st.session_state.get("run_diag"):
    st.session_state["run_diag"] = False
    active_key, _ = get_active_key()
    resume        = st.session_state["resume_text"]
    job_t         = st.session_state.get("job_target", "")

    prompt = f"""Analyze this resume. Return ONLY valid JSON — no markdown, no extra text, no explanation.

JSON schema:
{{
  "overall_score": <integer 0-100>,
  "headline": "<verdict in 10 words max>",
  "summary": "<2-3 honest sentences about this resume>",
  "sub_scores": {{
    "Formatting & Clarity": <0-100>,
    "Impact & Quantification": <0-100>,
    "ATS Compatibility": <0-100>,
    "Skills Relevance": <0-100>,
    "Structure & Flow": <0-100>
  }},
  "skills": {{
    "strong":  ["skill", ...],
    "improve": ["skill", ...],
    "missing": ["skill", ...]
  }},
  "issues": [
    {{"severity": "critical|warning|info", "title": "<short title>", "description": "<1-2 sentences>"}},
    ...
  ]
}}

{"Target role: " + job_t if job_t else "General job application"}

RESUME:
{resume[:6000]}"""

    with st.spinner("🧠 Analyzing your resume with AI…"):
        try:
            client = anthropic.Anthropic(api_key=active_key)
            msg = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1600,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = msg.content[0].text.strip()
            raw = raw.replace("```json","").replace("```","").strip()
            data = json.loads(raw)
            st.session_state["analysis"]  = data
            st.session_state["rewritten"] = None
            consume_try()
            st.rerun()
        except json.JSONDecodeError as e:
            st.error(f"⚠️ AI returned unexpected format. Try again.\n\nDetails: {e}")
        except anthropic.AuthenticationError:
            st.error("❌ Invalid API key — check your key in the sidebar.")
        except Exception as e:
            st.error(f"❌ Error: {e}")