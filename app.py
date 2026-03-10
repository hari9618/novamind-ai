import streamlit as st
import google.generativeai as genai
import uuid, base64, json, datetime, os

# ── API Key (use env var for safety, fallback to direct key) ──
genai.configure(api_key=os.environ.get("GEMINI_API_KEY", "Paste your - api key here "))

st.set_page_config(page_title="NovaMind AI", page_icon="🌌", layout="wide", initial_sidebar_state="expanded")

# ════════════════════════════════════════════════════════════════
#  PERSONAS
# ════════════════════════════════════════════════════════════════
PERSONAS = {
    "✦ Assistant": {"prompt": "You are a helpful, thoughtful AI assistant. Be clear, concise, and friendly.", "color": "#6366f1", "desc": "General purpose helper"},
    "💻 Coder":    {"prompt": "You are an expert software engineer. Give precise, production-ready code with explanations. Always use code blocks.", "color": "#10b981", "desc": "Code & debugging expert"},
    "🎓 Teacher":  {"prompt": "You are a brilliant teacher. Explain everything step by step using analogies.", "color": "#f59e0b", "desc": "Learn anything clearly"},
    "✍️ Writer":   {"prompt": "You are a creative writing expert. Help with storytelling, poetry, essays.", "color": "#ec4899", "desc": "Creative & professional writing"},
    "🔬 Analyst":  {"prompt": "You are a data analyst. Be precise, evidence-based, use bullet points.", "color": "#06b6d4", "desc": "Research & data analysis"},
}

# ════════════════════════════════════════════════════════════════
#  SESSION STATE
# ════════════════════════════════════════════════════════════════
if "chats"        not in st.session_state: st.session_state.chats = {}
if "current_chat" not in st.session_state:
    cid = str(uuid.uuid4()); st.session_state.current_chat = cid
    st.session_state.chats[cid] = {"messages": [], "title": "New Chat"}
if "chat_counter" not in st.session_state: st.session_state.chat_counter = 1
if "persona"      not in st.session_state: st.session_state.persona = "✦ Assistant"
if "tts_on"       not in st.session_state: st.session_state.tts_on = False

def get_msgs(): return st.session_state.chats[st.session_state.current_chat]["messages"]

def export_txt():
    lines = ["="*36, "  NovaMind AI - Chat Export", "="*36,
             "Date: " + datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
             "Persona: " + st.session_state.persona, "="*36, ""]
    for m in get_msgs():
        lines.append("[" + ("You" if m["role"] == "user" else "NovaMind") + "]\n" + m["content"] + "\n")
    return "\n".join(lines)

def export_json():
    return json.dumps({"exported_at": datetime.datetime.now().isoformat(),
                       "persona": st.session_state.persona, "messages": get_msgs()}, indent=2)

def tts_js(text):
    clean = text.replace("**","").replace("*","").replace("#","").replace("`","").replace(">","").replace('"',"'").strip()[:700]
    escaped = json.dumps(clean)
    return "<script>(function(){if(!window.speechSynthesis)return;window.speechSynthesis.cancel();var u=new SpeechSynthesisUtterance("+escaped+");u.rate=0.95;u.pitch=1.05;u.volume=1.0;function speak(){var vs=window.speechSynthesis.getVoices();var v=vs.find(function(x){return x.name.indexOf('Google US')>-1||x.name.indexOf('Samantha')>-1||x.lang==='en-US';});if(v)u.voice=v;window.speechSynthesis.speak(u);}if(window.speechSynthesis.getVoices().length>0)speak();else window.speechSynthesis.onvoiceschanged=speak;})();</script>"

# ════════════════════════════════════════════════════════════════
#  CSS — Full styling + permanent sidebar fix
# ════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800;900&family=DM+Mono:wght@300;400&display=swap');

html, body { margin: 0; padding: 0; }

/* ── Main background ── */
[data-testid="stAppViewContainer"] {
    background: #080b14 !important;
    font-family: 'Syne', sans-serif;
    color: #e8eaf0;
}
[data-testid="stAppViewContainer"]::before {
    content: '';
    position: fixed; top: 0; left: 0; right: 0; bottom: 0;
    z-index: -1; pointer-events: none;
    background:
        radial-gradient(ellipse 80% 60% at 20% 10%, rgba(99,102,241,0.12) 0%, transparent 60%),
        radial-gradient(ellipse 60% 50% at 80% 90%, rgba(16,185,129,0.08) 0%, transparent 55%);
    animation: bgPulse 8s ease-in-out infinite alternate;
}
@keyframes bgPulse { 0%{opacity:0.7} 100%{opacity:1.0} }

/* ══════════════════════════════════════════════════
   SIDEBAR — ALWAYS VISIBLE, NEVER COLLAPSES
══════════════════════════════════════════════════ */

/* 1. Hide the collapse (>>) button permanently */
[data-testid="collapsedControl"] {
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    overflow: hidden !important;
}

/* 2. Force sidebar always open and visible */
section[data-testid="stSidebar"] {
    background: #111827 !important;
    border-right: 2px solid #6366f1 !important;
    min-width: 280px !important;
    width: 280px !important;
    max-width: 280px !important;
    display: flex !important;
    flex-direction: column !important;
    position: relative !important;
    transform: translateX(0px) !important;
    margin-left: 0 !important;
    left: 0 !important;
    visibility: visible !important;
    opacity: 1 !important;
    z-index: 10 !important;
    transition: none !important;
}

/* 3. Override aria-expanded=false collapse transform */
section[data-testid="stSidebar"][aria-expanded="false"] {
    transform: translateX(0px) !important;
    margin-left: 0 !important;
    width: 280px !important;
    min-width: 280px !important;
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
}

/* 4. Inner scroll area */
section[data-testid="stSidebar"] > div:first-child {
    background: #111827 !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    height: 100vh !important;
    min-height: 100vh !important;
    padding: 1.5rem 1rem 2rem !important;
    width: 100% !important;
    box-sizing: border-box !important;
}

/* 5. All text in sidebar */
section[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

/* 6. Sidebar buttons */
section[data-testid="stSidebar"] .stButton > button {
    width: 100% !important;
    background: #1f2937 !important;
    border: 1px solid #4f46e5 !important;
    color: #e0e7ff !important;
    border-radius: 8px !important;
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    padding: 0.55rem 1rem !important;
    text-align: left !important;
    margin-bottom: 0.35rem !important;
    transition: background 0.2s !important;
    cursor: pointer !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: #312e81 !important;
    color: #ffffff !important;
}

/* 7. Selectbox */
section[data-testid="stSidebar"] [data-baseweb="select"] > div:first-child {
    background: #1f2937 !important;
    border: 1px solid #4f46e5 !important;
    border-radius: 8px !important;
    color: #e0e7ff !important;
}
section[data-testid="stSidebar"] [data-baseweb="select"] span { color: #e0e7ff !important; }
[data-baseweb="menu"] { background: #1f2937 !important; border: 1px solid #4f46e5 !important; border-radius: 8px !important; }
[data-baseweb="menu"] li { color: #e0e7ff !important; background: transparent !important; }
[data-baseweb="menu"] li:hover { background: #312e81 !important; }

/* 8. Labels, paragraphs, captions */
section[data-testid="stSidebar"] label   { color: #e0e7ff !important; }
section[data-testid="stSidebar"] p       { color: #9ca3af !important; }
section[data-testid="stSidebar"] small   { color: #6b7280 !important; }
section[data-testid="stSidebar"] .stCaption { color: #6b7280 !important; }

/* 9. Download buttons */
section[data-testid="stSidebar"] .stDownloadButton > button {
    width: 100% !important;
    background: #1f2937 !important;
    border: 1px solid #4f46e5 !important;
    color: #e0e7ff !important;
    border-radius: 8px !important;
    font-size: 0.82rem !important;
    padding: 0.52rem 1rem !important;
    text-align: left !important;
    margin-bottom: 0.3rem !important;
    transition: background 0.2s !important;
    cursor: pointer !important;
}
section[data-testid="stSidebar"] .stDownloadButton > button:hover { background: #312e81 !important; }

/* 10. Toggle */
section[data-testid="stSidebar"] .stToggle label { color: #e0e7ff !important; }

/* 11. Divider */
section[data-testid="stSidebar"] hr { border-color: rgba(99,102,241,0.3) !important; margin: 0.8rem 0 !important; }

/* ── Main container — DO NOT use margin:auto (hides sidebar!) ── */
header[data-testid="stHeader"] {
    background: rgba(8,11,20,0.95) !important;
    border-bottom: 1px solid rgba(99,102,241,0.2) !important;
}
#MainMenu  { visibility: hidden !important; }
footer     { visibility: hidden !important; }
[data-testid="stToolbar"] { display: none !important; }

/* !! KEY FIX: margin:0 NOT margin:0 auto — auto was covering sidebar !! */
.main .block-container {
    max-width: 860px !important;
    padding: 1.5rem 2rem 7rem !important;
    margin: 0 !important;
    position: relative;
    z-index: 1;
}

/* ── Header animations ── */
.nm-header { text-align:center; padding:2rem 0 1.2rem; animation:fadeDown 0.6s ease both; }
@keyframes fadeDown { from{opacity:0;transform:translateY(-18px)} to{opacity:1;transform:translateY(0)} }
.nm-icon-wrap { display:inline-block; margin-bottom:0.9rem; animation:iconFloat 4s ease-in-out infinite; }
@keyframes iconFloat { 0%,100%{transform:translateY(0px)} 40%{transform:translateY(-8px)} 70%{transform:translateY(-3px)} }
.nm-wordmark {
    font-size:3rem; font-weight:900; letter-spacing:-0.05em; line-height:1;
    display:inline-block;
    background: linear-gradient(155deg,#ffffff 0%,#c7d2fe 20%,#6366f1 45%,#6ee7b7 70%,#a5f3fc 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
    filter: drop-shadow(0 0 28px rgba(99,102,241,0.7)) drop-shadow(0 0 60px rgba(99,102,241,0.35));
    animation: glowPulse 3s ease-in-out infinite alternate;
}
@keyframes glowPulse {
    0%   { filter: drop-shadow(0 0 18px rgba(99,102,241,0.5)) drop-shadow(0 0 40px rgba(99,102,241,0.2)); }
    100% { filter: drop-shadow(0 0 42px rgba(99,102,241,0.95)) drop-shadow(0 0 90px rgba(99,102,241,0.45)); }
}
.nm-tagline { font-family:'DM Mono',monospace; font-size:0.7rem; letter-spacing:0.18em; text-transform:uppercase; color:rgba(165,180,252,0.5); margin-top:0.45rem; }
.nm-status { display:inline-flex; align-items:center; gap:7px; background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.3); color:#6ee7b7; font-family:'DM Mono',monospace; font-size:0.65rem; padding:0.28rem 0.8rem; border-radius:20px; letter-spacing:0.1em; margin-top:0.7rem; }
.nm-status-dot { width:6px; height:6px; background:#10b981; border-radius:50%; animation:sdot 2s ease-in-out infinite; }
@keyframes sdot { 0%,100%{box-shadow:0 0 0 0 rgba(16,185,129,0.6)} 50%{box-shadow:0 0 0 5px rgba(16,185,129,0)} }

/* ── Welcome cards ── */
.welcome-grid { display:grid; grid-template-columns:1fr 1fr; gap:1rem; margin:1.8rem 0; animation:fadeUp 0.6s 0.2s ease both; }
@keyframes fadeUp { from{opacity:0;transform:translateY(18px)} to{opacity:1;transform:translateY(0)} }
.welcome-card { background:rgba(15,19,32,0.85); border:1px solid rgba(99,102,241,0.2); border-radius:14px; padding:1.15rem 1.3rem; transition:border-color 0.25s,background 0.25s,transform 0.25s; }
.welcome-card:hover { border-color:rgba(99,102,241,0.5); background:rgba(99,102,241,0.1); transform:translateY(-4px); }
.welcome-card .card-icon  { font-size:1.4rem; margin-bottom:0.4rem; }
.welcome-card .card-title { font-size:0.87rem; font-weight:600; color:#c7d2fe; margin-bottom:0.28rem; }
.welcome-card .card-desc  { font-family:'DM Mono',monospace; font-size:0.7rem; color:rgba(165,180,252,0.5); line-height:1.55; }

/* ── Chat messages ── */
[data-testid="stChatMessage"] { background:transparent !important; border:none !important; padding:0.15rem 0 !important; animation:msgIn 0.3s ease both; }
@keyframes msgIn { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) .stMarkdown {
    background: linear-gradient(135deg,rgba(99,102,241,0.22),rgba(139,92,246,0.18)) !important;
    border: 1px solid rgba(99,102,241,0.35) !important;
    border-radius: 18px 18px 4px 18px !important;
    padding: 0.88rem 1.2rem !important;
    color: #e8eaf0 !important;
    max-width: 78% !important;
    margin-left: auto !important;
    box-shadow: 0 4px 20px rgba(99,102,241,0.18);
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) .stMarkdown {
    background: rgba(15,19,32,0.9) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 18px 18px 18px 4px !important;
    padding: 0.88rem 1.2rem !important;
    color: #d1d5db !important;
    max-width: 85% !important;
    box-shadow: 0 4px 22px rgba(0,0,0,0.35);
}
[data-testid="chatAvatarIcon-user"]      { background:linear-gradient(135deg,#6366f1,#8b5cf6) !important; border-radius:50% !important; box-shadow:0 0 14px rgba(99,102,241,0.5); }
[data-testid="chatAvatarIcon-assistant"] { background:linear-gradient(135deg,#10b981,#059669) !important; border-radius:50% !important; box-shadow:0 0 14px rgba(16,185,129,0.45); }

/* ── Chat input ── */
[data-testid="stChatInput"] { background:rgba(15,19,32,0.96) !important; border:1px solid rgba(99,102,241,0.35) !important; border-radius:16px !important; box-shadow:0 0 0 1px rgba(99,102,241,0.1),0 8px 40px rgba(0,0,0,0.42) !important; transition:border-color 0.3s,box-shadow 0.3s; }
[data-testid="stChatInput"]:focus-within { border-color:rgba(99,102,241,0.65) !important; box-shadow:0 0 0 3px rgba(99,102,241,0.15),0 8px 40px rgba(0,0,0,0.42) !important; }
[data-testid="stChatInput"] textarea { background:transparent !important; color:#e8eaf0 !important; font-family:'Syne',sans-serif !important; font-size:0.95rem !important; }
[data-testid="stChatInput"] textarea::placeholder { color:rgba(165,180,252,0.35) !important; }

/* ── Expander / code / scrollbar ── */
[data-testid="stExpander"] { background:rgba(15,19,32,0.82) !important; border:1px solid rgba(99,102,241,0.2) !important; border-radius:12px !important; }
code { font-family:'DM Mono',monospace !important; font-size:0.84em !important; background:rgba(99,102,241,0.12) !important; padding:0.1em 0.4em !important; border-radius:4px !important; }
pre  { background:rgba(0,0,0,0.4) !important; border:1px solid rgba(99,102,241,0.15) !important; border-radius:10px !important; padding:1rem !important; }
::-webkit-scrollbar       { width:5px; }
::-webkit-scrollbar-track { background:transparent; }
::-webkit-scrollbar-thumb { background:rgba(99,102,241,0.3); border-radius:10px; }

/* ── SVG orbit animations ── */
@keyframes orbitSpin  { from{transform:rotate(-28deg)} to{transform:rotate(332deg)}  }
@keyframes orbitSpin2 { from{transform:rotate(55deg)}  to{transform:rotate(415deg)}  }
@keyframes orbitSpin3 { from{transform:rotate(10deg)}  to{transform:rotate(-350deg)} }
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  JS — Force sidebar open on every render, watch for rerenders
# ════════════════════════════════════════════════════════════════
st.markdown("""
<script>
(function() {
    function fixSidebar() {
        var doc = window.parent.document;

        // Force sidebar always visible
        var sb = doc.querySelector('section[data-testid="stSidebar"]');
        if (sb) {
            sb.style.setProperty('transform',   'translateX(0px)', 'important');
            sb.style.setProperty('margin-left', '0px',             'important');
            sb.style.setProperty('width',       '280px',           'important');
            sb.style.setProperty('min-width',   '280px',           'important');
            sb.style.setProperty('display',     'flex',            'important');
            sb.style.setProperty('visibility',  'visible',         'important');
            sb.style.setProperty('opacity',     '1',               'important');
            // If Streamlit marked it collapsed, flip it
            if (sb.getAttribute('aria-expanded') === 'false') {
                sb.setAttribute('aria-expanded', 'true');
            }
        }

        // Hide the >> collapse button
        var btn = doc.querySelector('[data-testid="collapsedControl"]');
        if (btn) btn.style.setProperty('display', 'none', 'important');
    }

    // Run on load at multiple intervals to catch delayed renders
    fixSidebar();
    [100, 300, 700, 1500].forEach(function(t){ setTimeout(fixSidebar, t); });

    // Watch for any DOM changes (Streamlit rerenders on every interaction)
    var mo = new MutationObserver(function(){ fixSidebar(); });
    mo.observe(window.parent.document.body, {
        childList: true, subtree: true, attributes: true,
        attributeFilter: ['aria-expanded', 'style', 'class']
    });
})();
</script>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════════
with st.sidebar:
    pi = PERSONAS[st.session_state.persona]

    # Header
    st.markdown(
        '<div style="display:flex;align-items:center;gap:12px;padding:0.4rem 0 1.2rem;'
        'border-bottom:2px solid #4f46e5;margin-bottom:1.2rem;">'
        '<div style="width:42px;height:42px;flex-shrink:0;background:linear-gradient(135deg,#6366f1,#10b981);'
        'border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;">🌌</div>'
        '<div>'
        '<div style="font-weight:800;font-size:1rem;color:#ffffff;">NovaMind AI</div>'
        '<div style="font-size:0.6rem;color:#6b7280;letter-spacing:0.1em;font-family:monospace;">GEMINI 2.5 FLASH</div>'
        '</div></div>',
        unsafe_allow_html=True
    )

    # Persona selector
    st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#9ca3af;text-transform:uppercase;'
                'letter-spacing:0.1em;margin:0 0 0.5rem;">🎭 AI Persona</p>', unsafe_allow_html=True)
    sel = st.selectbox("Persona", list(PERSONAS.keys()),
                       index=list(PERSONAS.keys()).index(st.session_state.persona),
                       label_visibility="collapsed")
    if sel != st.session_state.persona:
        st.session_state.persona = sel; st.rerun()

    pi = PERSONAS[st.session_state.persona]
    st.markdown(
        '<div style="font-size:0.72rem;margin:0.3rem 0 1rem;padding:0.4rem 0.8rem;'
        'background:rgba(99,102,241,0.15);border-left:3px solid ' + pi['color'] + ';'
        'border-radius:0 8px 8px 0;color:#e0e7ff;">' + pi['desc'] + '</div>',
        unsafe_allow_html=True
    )

    # Voice TTS toggle
    st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#9ca3af;text-transform:uppercase;'
                'letter-spacing:0.1em;margin:0 0 0.5rem;">🔊 Voice</p>', unsafe_allow_html=True)
    st.session_state.tts_on = st.toggle("Read responses aloud", value=st.session_state.tts_on)

    st.divider()

    # New conversation
    if st.button("＋  New Conversation", use_container_width=True):
        cid = str(uuid.uuid4()); st.session_state.chat_counter += 1
        st.session_state.current_chat = cid
        st.session_state.chats[cid] = {"messages": [], "title": "Chat " + str(st.session_state.chat_counter)}
        st.rerun()

    # Conversation history
    st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#9ca3af;text-transform:uppercase;'
                'letter-spacing:0.1em;margin:0.8rem 0 0.5rem;">💬 Conversations</p>', unsafe_allow_html=True)
    for cid, chat_data in reversed(list(st.session_state.chats.items())):
        title  = chat_data.get("title", "Chat")
        is_cur = (cid == st.session_state.current_chat)
        label  = ("◉  " if is_cur else "○  ") + (title[:22] + "…" if len(title) > 22 else title)
        if st.button(label, key="chat_" + cid, use_container_width=True):
            st.session_state.current_chat = cid; st.rerun()

    st.divider()

    # Export
    st.markdown('<p style="font-size:0.72rem;font-weight:700;color:#9ca3af;text-transform:uppercase;'
                'letter-spacing:0.1em;margin:0 0 0.5rem;">📊 Export</p>', unsafe_allow_html=True)
    msgs = get_msgs()
    if msgs:
        st.download_button("⬇  Download TXT",  data=export_txt(),
                           file_name="novamind_" + str(datetime.date.today()) + ".txt",
                           mime="text/plain",       use_container_width=True)
        st.download_button("⬇  Download JSON", data=export_json(),
                           file_name="novamind_" + str(datetime.date.today()) + ".json",
                           mime="application/json", use_container_width=True)
        st.caption(str(len(msgs)) + " messages saved")
    else:
        st.caption("Start chatting to export.")

    st.divider()

    # Clear chat
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🗑  Clear", use_container_width=True):
            st.session_state.chats[st.session_state.current_chat]["messages"] = []; st.rerun()
    with c2:
        st.caption(str(len(get_msgs())) + " msgs")


# ════════════════════════════════════════════════════════════════
#  MAIN AREA
# ════════════════════════════════════════════════════════════════
current_chat = st.session_state.chats[st.session_state.current_chat]
messages     = current_chat["messages"]

ICON_SVG = '<svg width="88" height="88" viewBox="0 0 88 88" fill="none" xmlns="http://www.w3.org/2000/svg" style="filter:drop-shadow(0 0 16px rgba(99,102,241,0.8)) drop-shadow(0 0 40px rgba(99,102,241,0.4));"><defs><radialGradient id="sg" cx="42%" cy="32%" r="58%"><stop offset="0%" stop-color="#ffffff" stop-opacity="0.95"/><stop offset="30%" stop-color="#6366f1"/><stop offset="100%" stop-color="#080b14" stop-opacity="0.7"/></radialGradient><radialGradient id="o1g" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#6366f1" stop-opacity="0.95"/><stop offset="100%" stop-color="#6366f1" stop-opacity="0.0"/></radialGradient><radialGradient id="o2g" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#6ee7b7" stop-opacity="0.9"/><stop offset="100%" stop-color="#10b981" stop-opacity="0.0"/></radialGradient><linearGradient id="rg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#ffffff" stop-opacity="0.65"/><stop offset="50%" stop-color="#6366f1" stop-opacity="0.4"/><stop offset="100%" stop-color="#6ee7b7" stop-opacity="0.5"/></linearGradient></defs><circle cx="44" cy="44" r="42" stroke="#6366f1" stroke-width="0.7" stroke-opacity="0.2" fill="none"/><ellipse cx="44" cy="44" rx="38" ry="13" stroke="url(#o1g)" stroke-width="1.6" fill="none" transform="rotate(-28 44 44)" opacity="0.8" style="animation:orbitSpin 6s linear infinite;transform-origin:44px 44px;transform-box:fill-box;"/><ellipse cx="44" cy="44" rx="32" ry="10" stroke="url(#o2g)" stroke-width="1.1" fill="none" transform="rotate(55 44 44)" opacity="0.65" style="animation:orbitSpin2 9s linear infinite;transform-origin:44px 44px;transform-box:fill-box;"/><ellipse cx="44" cy="44" rx="42" ry="7" stroke="rgba(255,255,255,0.1)" stroke-width="0.7" fill="none" transform="rotate(10 44 44)" opacity="0.5" style="animation:orbitSpin3 14s linear infinite;transform-origin:44px 44px;transform-box:fill-box;"/><circle cx="44" cy="44" r="24" fill="url(#sg)"/><circle cx="44" cy="44" r="24" stroke="url(#rg)" stroke-width="1.4" fill="none"/><ellipse cx="37" cy="37" rx="9.5" ry="6" fill="white" opacity="0.17" transform="rotate(-22 37 37)"/><ellipse cx="36" cy="36" rx="4" ry="2.6" fill="white" opacity="0.38" transform="rotate(-22 36 36)"/><circle cx="34" cy="34" r="1.4" fill="white" opacity="0.55"/><circle cx="38" cy="44" r="2.2" fill="white" opacity="0.55"/><circle cx="50" cy="42" r="1.8" fill="white" opacity="0.45"/><circle cx="44" cy="52" r="1.8" fill="#6ee7b7" opacity="0.65"/><circle cx="51" cy="50" r="1.4" fill="#6366f1" opacity="0.65"/><line x1="38" y1="44" x2="50" y2="42" stroke="white" stroke-width="0.5" opacity="0.25"/><line x1="50" y1="42" x2="44" y2="52" stroke="#6ee7b7" stroke-width="0.5" opacity="0.25"/><line x1="38" y1="44" x2="44" y2="52" stroke="white" stroke-width="0.5" opacity="0.2"/><path d="M44 12 L45.7 17.5 L51.5 19.3 L45.7 21.1 L44 26.6 L42.3 21.1 L36.5 19.3 L42.3 17.5 Z" fill="white" opacity="0.95"/><path d="M73 33 L73.9 35.8 L76.7 36.7 L73.9 37.6 L73 40.4 L72.1 37.6 L69.3 36.7 L72.1 35.8 Z" fill="#6366f1" opacity="0.9"/><path d="M15 57 L15.7 59.4 L18.1 60.1 L15.7 60.8 L15 63.2 L14.3 60.8 L11.9 60.1 L14.3 59.4 Z" fill="#6ee7b7" opacity="0.85"/><circle cx="70" cy="19" r="1.5" fill="white" opacity="0.7"/><circle cx="16" cy="29" r="1.1" fill="#6366f1" opacity="0.8"/><circle cx="76" cy="61" r="1.2" fill="#6ee7b7" opacity="0.7"/></svg>'

st.markdown(
    '<div class="nm-header">'
    '<div class="nm-icon-wrap">' + ICON_SVG + '</div>'
    '<div><span class="nm-wordmark">NovaMind AI</span></div>'
    '<div class="nm-tagline">Powered by Google Gemini 2.5 Flash &nbsp;&middot;&nbsp; ' + st.session_state.persona + '</div>'
    '<div style="margin-top:0.7rem;"><span class="nm-status"><span class="nm-status-dot"></span>MODEL ONLINE</span></div>'
    '</div>',
    unsafe_allow_html=True
)

with st.expander("📎  Attach a file or image for analysis", expanded=False):
    uploaded_file = st.file_uploader("file", type=["png","jpg","jpeg","webp","pdf","txt","py","md","csv"],
                                     label_visibility="collapsed")

if not messages:
    st.markdown("""
<div class="welcome-grid">
    <div class="welcome-card"><div class="card-icon">🎤</div><div class="card-title">Voice Ready</div><div class="card-desc">Enable TTS in sidebar — every response read aloud naturally.</div></div>
    <div class="welcome-card"><div class="card-icon">📁</div><div class="card-title">File &amp; Image Analysis</div><div class="card-desc">Upload images, PDFs, code files — Gemini analyses them all.</div></div>
    <div class="welcome-card"><div class="card-icon">🎭</div><div class="card-title">5 AI Personas</div><div class="card-desc">Switch mode in sidebar: Assistant, Coder, Teacher, Writer, Analyst.</div></div>
    <div class="welcome-card"><div class="card-icon">📊</div><div class="card-title">Export &amp; History</div><div class="card-desc">All chats saved in sidebar. Download as TXT or JSON anytime.</div></div>
</div>""", unsafe_allow_html=True)

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Message NovaMind…  (📎 attach a file above)")

if prompt:
    if len(messages) == 0:
        current_chat["title"] = prompt[:28] + ("…" if len(prompt) > 28 else "")
    f_name  = uploaded_file.name   if uploaded_file else None
    f_bytes = uploaded_file.read() if uploaded_file else None
    f_type  = uploaded_file.type   if uploaded_file else None

    with st.chat_message("user"):
        st.markdown(("📎 **" + f_name + "**\n\n" if f_name else "") + prompt)
    messages.append({"role": "user", "content": prompt + ("\n\n📎 *" + f_name + "*" if f_name else "")})

    mdl = genai.GenerativeModel("models/gemini-2.5-flash",
                                system_instruction=PERSONAS[st.session_state.persona]["prompt"])
    answer = ""
    with st.chat_message("assistant"):
        with st.spinner("🌌  NovaMind is thinking…"):
            try:
                if f_bytes:
                    parts = []
                    if f_type and f_type.startswith("image/"):
                        parts.append({"inline_data": {"mime_type": f_type, "data": base64.b64encode(f_bytes).decode()}})
                        parts.append({"text": "Analyse this image in detail. User says: " + prompt})
                    elif f_type == "application/pdf":
                        parts.append({"inline_data": {"mime_type": "application/pdf", "data": base64.b64encode(f_bytes).decode()}})
                        parts.append({"text": "Analyse this PDF. User says: " + prompt})
                    else:
                        txt = f_bytes.decode("utf-8", errors="replace")
                        parts.append({"text": "File '" + f_name + "':\n```\n" + txt[:12000] + "\n```\n\nUser: " + prompt + "\n\nAnalyse in detail."})
                    answer = mdl.generate_content(parts).text
                else:
                    history = [{"role": "user" if m["role"] == "user" else "model",
                                "parts": [{"text": m["content"]}]} for m in messages[:-1]]
                    answer = mdl.start_chat(history=history).send_message(prompt).text
            except Exception as e:
                answer = "⚠️ **Error:** " + str(e)
        st.markdown(answer)

    if st.session_state.tts_on and answer and not answer.startswith("⚠️"):
        st.components.v1.html(tts_js(answer), height=0, scrolling=False)

    messages.append({"role": "assistant", "content": answer})
    st.session_state.chats[st.session_state.current_chat]["messages"] = messages
