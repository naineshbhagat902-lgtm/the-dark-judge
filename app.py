"""नरक.exe — यमराज का AI दरबार | Streamlit + Groq Voice AI"""
import html
import io
import os
import sqlite3
import tempfile
import time
from datetime import datetime

import streamlit as st
from gtts import gTTS
from groq import Groq

st.set_page_config(
    page_title="नरक.exe | यमराज का AI दरबार",
    page_icon="💀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- CONFIG / DATA
DB_PATH = os.path.join(tempfile.gettempdir(), "narak_ai.db")
CHAT_MODEL = "openai/gpt-oss-20b"
AUDIO_MODEL = "whisper-large-v3-turbo"

SINS = [
    ("assignment", 20, "असाइनमेंट कॉपी किया"),
    ("proxy", 30, "प्रॉक्सी अटेंडेंस लगाई"),
    ("code", 18, "पूरा कोड इंटरनेट से उठाया"),
    ("bunk", 10, "सुबह 8 बजे की क्लास बंक की"),
    ("sleep", 8, "लेक्चर में सो गया"),
    ("group", 25, "ग्रुप प्रोजेक्ट में काम नहीं किया"),
    ("cram", 12, "एग्ज़ाम से एक रात पहले सिलेबस खोला"),
    ("mess", 10, "मेस के खाने की बुराई की"),
    ("charger", 15, "दोस्त का चार्जर वापस नहीं किया"),
    ("tiffin", 16, "दोस्त का टिफ़िन चुरा लिया"),
    ("viva", 22, "वाइवा में आत्मविश्वास से गलत जवाब दिया"),
    ("tomorrow", 14, "कल पक्का आने का वादा करके गायब हो गया"),
]
SIN = {x[0]: x for x in SINS}

CIRCLES = [
    (0, "लिम्बो — वेटिंग रूम", ["आज की चाय तुम्हारी तरफ़ से।", "कल की अटेंडेंस शीट तुम भरोगे।"]),
    (30, "दूसरा घेरा — टालमटोल", ["7 दिन तक अलार्म टोन होगी: उठ जा भाई!", "डेडलाइन से एक घंटा पहले सबमिट करना होगा।"]),
    (80, "तीसरा घेरा — मेस का महाभारत", ["7 दिन तक सिर्फ़ मेस का खाना।", "कैंटीन का सबसे पुराना समोसा तुम्हारा।"]),
    (150, "चौथा घेरा — कॉपी-पेस्ट लोक", ["अगले एग्ज़ाम में सिर्फ़ अपना दिमाग़।", "लैब रिकॉर्ड हाथ से तीन बार लिखना होगा।"]),
    (250, "पाँचवाँ घेरा — ग्रुप प्रोजेक्ट का क्रोध", ["अगला ग्रुप प्रोजेक्ट अकेले करोगे।", "40 स्लाइड की PPT, फ़ॉन्ट Comic Sans."]),
    (380, "नौवाँ घेरा — यमराज का निजी दरबार", ["सर के सामने 5 मिनट लाइव कोड समझाओ।", "पूरे ग्रुप को ट्रीट, बिल तुम्हारा।"]),
]
MAX_DEPTH = CIRCLES[-1][0]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Hind:wght@400;500;600;700;800&family=Rajdhani:wght@500;600;700&display=swap');
:root { --red:#ff4d4d; --gold:#ffb454; --ink:#f6e9df; }
html, body, [class*="css"] { font-family:'Hind',sans-serif; }
.stApp { background:
 radial-gradient(ellipse at 12% 0%, rgba(130,18,30,.32), transparent 34%),
 radial-gradient(ellipse at 88% 8%, rgba(255,92,40,.13), transparent 30%),
 linear-gradient(145deg,#10090d 0%,#1b0c12 48%,#10090d 100%); }
.block-container { padding-top:1.6rem; max-width:1280px; }
h1,h2,h3 { font-family:'Rajdhani','Hind',sans-serif !important; letter-spacing:.4px; }
.hero { border:1px solid rgba(255,120,90,.28); border-radius:24px; padding:28px 30px;
 background:linear-gradient(120deg,rgba(85,12,24,.88),rgba(32,13,20,.82));
 box-shadow:0 18px 60px rgba(0,0,0,.28); margin-bottom:18px; }
.hero-kicker { color:#ffb454; letter-spacing:3px; font-size:12px; font-weight:800; }
.hero-title { color:#fff1e8; font-size:clamp(38px,6vw,66px); line-height:1.02; font-weight:800; margin:5px 0; }
.hero-sub { color:#e6c9bd; font-size:17px; max-width:780px; }
.panel { border:1px solid rgba(255,255,255,.10); border-radius:18px; padding:18px;
 background:rgba(255,255,255,.045); }
.tag { display:inline-block; border:1px solid rgba(255,180,84,.35); color:#ffc477;
 padding:4px 10px; border-radius:30px; font-size:12px; margin-right:6px; }
.small-muted { color:#bda9a6; font-size:13px; }
div[data-testid="stMetric"] { background:rgba(255,255,255,.045); padding:14px; border-radius:15px; border:1px solid rgba(255,255,255,.08); }
.stButton>button[kind="primary"] { background:linear-gradient(90deg,#e43d42,#ff7b35); border:0; color:white; font-weight:800; }
.stButton>button { border-radius:12px; }
div[data-testid="stAudio"] { border-radius:14px; }
hr { border-color:rgba(255,255,255,.12); }
</style>
""", unsafe_allow_html=True)


def get_secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return os.environ.get(name, default)


def get_client():
    key = get_secret("GROQ_API_KEY")
    return Groq(api_key=key) if key else None


def db():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS players(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            total INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS confessions(
            id INTEGER PRIMARY KEY AUTOINCREMENT, player_id INTEGER NOT NULL,
            confession TEXT NOT NULL, sin_key TEXT, severity INTEGER NOT NULL,
            score INTEGER NOT NULL, ai_reply TEXT NOT NULL, ts REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_confessions_player ON confessions(player_id);
        """)
init_db()


def circle_index(total):
    idx = 0
    for i, item in enumerate(CIRCLES):
        if total >= item[0]:
            idx = i
    return idx


def score_confession(sin_key, severity, repeats):
    weight = SIN[sin_key][1] if sin_key in SIN else 12
    return round(weight * (0.6 + 0.2 * severity) * (1 + 0.25 * min(repeats, 5)))


def create_player(name):
    with db() as con:
        cur = con.execute("INSERT INTO players(name,created) VALUES(?,?)", (name, time.time()))
        return cur.lastrowid


def get_player(pid):
    if not pid:
        return None
    with db() as con:
        return con.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()


def player_history(pid, limit=5):
    with db() as con:
        return con.execute(
            "SELECT confession,ai_reply,score FROM confessions WHERE player_id=? ORDER BY id DESC LIMIT ?",
            (pid, limit)
        ).fetchall()


def save_confession(pid, confession, sin_key, severity, reply):
    with db() as con:
        repeats = 0
        if sin_key:
            repeats = con.execute(
                "SELECT COUNT(*) FROM confessions WHERE player_id=? AND sin_key=?",
                (pid, sin_key)
            ).fetchone()[0]
        points = score_confession(sin_key, severity, repeats)
        con.execute(
            "INSERT INTO confessions(player_id,confession,sin_key,severity,score,ai_reply,ts) VALUES(?,?,?,?,?,?,?)",
            (pid, confession, sin_key, severity, points, reply, time.time())
        )
        con.execute("UPDATE players SET total=total+? WHERE id=?", (points, pid))
        total = con.execute("SELECT total FROM players WHERE id=?", (pid,)).fetchone()[0]
        rank = con.execute("SELECT COUNT(*)+1 FROM players WHERE total>?", (total,)).fetchone()[0]
    return points, total, rank


def transcribe_audio(client, audio_file):
    raw = audio_file.getvalue()
    if not raw:
        raise ValueError("आवाज़ रिकॉर्ड नहीं हुई। फिर से बोलकर रिकॉर्ड करो।")
    result = client.audio.transcriptions.create(
        file=(audio_file.name or "student_audio.wav", raw),
        model=AUDIO_MODEL,
        language="hi",
        prompt="भारतीय कॉलेज के छात्र की हिंदी बातचीत। कॉलेज, अटेंडेंस, असाइनमेंट, प्रोजेक्ट, वाइवा जैसे शब्द सही लिखें।",
        response_format="json",
        temperature=0.0,
    )
    return (result.text or "").strip()


def ai_roast(client, name, confession, tone, history):
    system_prompt = f"""
तुम 'यमराज.exe' नाम के कॉलेज-थीम वाले AI गेम के यमराज हो।
तुम्हारा काम छात्र की कही हुई बात पर हिंदी में मजेदार, तेज़, witty और theatrical जवाब देना है।
टोन: {tone}
नियम:
- केवल स्वाभाविक बोलचाल वाली हिंदी में जवाब दो। अधिकतम 2-4 छोटे वाक्य।
- जवाब छात्र ने अभी जो कहा है उसी से जुड़ा हो; generic जवाब नहीं।
- हल्का dark humour, savage sarcasm, clever punchline और कॉलेज life के references इस्तेमाल करो।
- गाली, जाति/धर्म/लिंग पर हमला, धमकी, sexual content या असली नुकसान की बात नहीं।
- छात्र को अपमानित करने के बजाय उसकी हरकत को roast करो।
- अंत में एक छोटा सवाल पूछ सकते हो जिससे छात्र अगली बात बताए।
- "मैं एक AI हूँ" मत कहना। कोई markdown या bullet नहीं।
छात्र का नाम: {name}
"""
    messages = [{"role": "system", "content": system_prompt}]
    for old in reversed(history[-3:]):
        messages.append({"role": "user", "content": old["confession"]})
        messages.append({"role": "assistant", "content": old["ai_reply"]})
    messages.append({"role": "user", "content": f"छात्र ने अभी कहा: {confession}\nअब यमराज की तरफ़ से मजेदार जवाब दो।"})
    result = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        temperature=0.95,
        max_completion_tokens=130,
    )
    return (result.choices[0].message.content or "").strip()


@st.cache_data(show_spinner=False, max_entries=250)
def make_voice(text):
    buf = io.BytesIO()
    gTTS(text=text, lang="hi", slow=False).write_to_fp(buf)
    return buf.getvalue()


def infer_sin(text):
    t = text.lower()
    keys = {
        "assignment": ["असाइनमेंट", "assignment", "कॉपी", "नकल"],
        "proxy": ["प्रॉक्सी", "proxy", "अटेंडेंस", "attendance"],
        "code": ["कोड", "code", "stackoverflow", "स्टैक"],
        "bunk": ["बंक", "bunk", "क्लास छोड़"],
        "sleep": ["सो गया", "सो गई", "नींद", "लेक्चर में सो"],
        "group": ["ग्रुप प्रोजेक्ट", "group project", "काम नहीं किया"],
        "cram": ["एक रात", "सिलेबस", "exam", "एग्ज़ाम"],
        "mess": ["मेस", "खाना", "mess"],
        "charger": ["चार्जर", "charger"],
        "tiffin": ["टिफिन", "टिफ़िन", "डब्बा"],
        "viva": ["वाइवा", "viva", "ब्लफ"],
        "tomorrow": ["कल पक्का", "नहीं आया", "गायब"],
    }
    for key, words in keys.items():
        if any(w in t for w in words):
            return key
    return None


def certificate_html(name, total, rank, circle):
    safe_name = html.escape(name)
    return f"""<!doctype html><html lang="hi"><meta charset="utf-8"><title>नरक.exe प्रमाणपत्र</title>
    <body style="background:#140a0d;color:#f8e8dc;font-family:Arial;padding:40px">
    <div style="max-width:760px;margin:auto;text-align:center;border:7px double #ef6548;padding:42px;background:#241016">
    <h1 style="color:#ff8056;font-size:48px">💀 नरक.exe</h1><h2>यमराज का आधिकारिक प्रमाणपत्र</h2>
    <p style="font-size:25px">यह प्रमाणित किया जाता है कि</p><h1>{safe_name}</h1>
    <p>ने कॉलेज के दरबार में अपने कारनामे कबूल किए हैं।</p>
    <h2 style="color:#ffbd70">{circle}</h2><p>कुल पाप अंक: <b>{total}</b> | रैंक: <b>#{rank}</b></p>
    <p>{datetime.now().strftime('%d-%m-%Y')}</p><h3>हस्ताक्षर: यमराज 👑</h3></div></body></html>"""


# ----------------------------- SIDEBAR
with st.sidebar:
    st.markdown("## 💀 नरक कंट्रोल रूम")
    page = st.radio("नेविगेशन", ["🎮 AI दरबार", "🏆 लाइव लीडरबोर्ड", "📜 गेम के नियम"])
    st.divider()
    tone = st.select_slider("यमराज का मूड", options=["हल्का मज़ाक", "सैवेज", "डार्क कॉमेडी"], value="डार्क कॉमेडी")
    voice_on = st.toggle("🔊 यमराज की आवाज़", value=True)
    st.caption("माइक से बोलो या टेक्स्ट लिखो। AI तुम्हारी बात सुनकर जवाब देगा।")
    with st.expander("⚙️ Admin"):
        admin_key = st.text_input("Admin password", type="password")
        if st.button("सभी स्कोर रीसेट करो"):
            if admin_key == get_secret("ADMIN_KEY", "change-me"):
                with db() as con:
                    con.execute("DELETE FROM confessions")
                    con.execute("DELETE FROM players")
                st.success("दरबार रीसेट हो गया।")
                st.rerun()
            else:
                st.error("पासवर्ड गलत है।")


# ----------------------------- HERO
st.markdown("""
<div class="hero">
  <div class="hero-kicker">THE AFTERLIFE COLLEGE EXPERIENCE · AI POWERED</div>
  <div class="hero-title">नरक<span style="color:#ff654d">.exe</span></div>
  <div class="hero-sub">यमराज का दरबार खुल चुका है। अपनी करतूतें बताओ — AI तुम्हारी बात सुनेगा,
  तुम्हें roast करेगा और तुम्हारी सज़ा का फैसला सुनाएगा।</div>
  <div style="margin-top:14px"><span class="tag">🎙️ Voice confession</span>
  <span class="tag">🤖 Live AI roast</span><span class="tag">🔊 Hindi voice-over</span>
  <span class="tag">🏆 Live leaderboard</span></div>
</div>
""", unsafe_allow_html=True)

client = get_client()

if page == "🎮 AI दरबार":
    pid = st.session_state.get("player_id")
    current_player = get_player(pid)
    if current_player is None:
        st.markdown("### 👤 पहले अपना नाम बताओ")
        name = st.text_input("दरबार में किस नाम से एंट्री चाहिए?", max_chars=24, placeholder="अपना नाम लिखो…")
        if st.button("⚡ दरबार में प्रवेश करो", type="primary", use_container_width=True):
            clean = name.strip()
            if len(clean) < 2:
                st.error("कम से कम 2 अक्षर का नाम लिखो।")
            else:
                st.session_state.player_id = create_player(clean)
                st.session_state.chat_log = []
                st.rerun()
        st.info("एक बार नाम डालो, फिर अपनी आवाज़ या टेक्स्ट से यमराज से बातचीत शुरू करो।")
    else:
        pid = current_player["id"]
        total = current_player["total"]
        ci = circle_index(total)
        m1, m2, m3 = st.columns(3)
        m1.metric("🔥 तुम्हारे पाप अंक", total)
        m2.metric("🕳️ तुम्हारा घेरा", CIRCLES[ci][1].split("—")[0])
        with db() as con:
            rank = con.execute("SELECT COUNT(*)+1 FROM players WHERE total>?", (total,)).fetchone()[0]
        m3.metric("🏆 मौजूदा रैंक", f"#{rank}")
        st.progress(min(total / MAX_DEPTH, 1.0), text=f"नरक की गहराई · {min(total, MAX_DEPTH)} / {MAX_DEPTH}")
        st.markdown("### 🎙️ अपनी बात यमराज को बताओ")
        st.write("उदाहरण: “मैंने प्रोजेक्ट में कुछ नहीं किया, लेकिन प्रेज़ेंटेशन में सबसे आगे खड़ा था।”")
        audio = st.audio_input("अपनी आवाज़ रिकॉर्ड करो (हिंदी में बोलो)", sample_rate=16000)
        typed = st.text_area("या यहाँ लिखो", max_chars=500, height=90, placeholder="यमराज, आज मैंने…")
        if st.button("⚖️ कबूल करो — AI से जवाब लो", type="primary", use_container_width=True):
            if not client:
                st.error("AI चालू करने के लिए Streamlit Secrets में GROQ_API_KEY जोड़ना ज़रूरी है। नीचे README में तरीका दिया है।")
            else:
                confession = typed.strip()
                try:
                    if audio is not None and not confession:
                        with st.spinner("🎧 यमराज तुम्हारी बात सुन रहे हैं…"):
                            confession = transcribe_audio(client, audio)
                    if not confession:
                        st.warning("पहले माइक से बोलो या टेक्स्ट लिखो।")
                    elif len(confession) < 3:
                        st.warning("थोड़ा और साफ़ बताओ, यमराज mind reader नहीं हैं… अभी तक।")
                    else:
                        history = player_history(pid)
                        with st.spinner("💀 यमराज जवाब सोच रहे हैं…"):
                            reply = ai_roast(client, current_player["name"], confession, tone, history)
                        if not reply:
                            reply = "तुम्हारी बात सुनकर चित्रगुप्त ने भी रजिस्टर बंद कर दिया। दोबारा बताओ!"
                        sin_key = infer_sin(confession)
                        severity = 4 if tone == "डार्क कॉमेडी" else 3
                        points, new_total, new_rank = save_confession(pid, confession, sin_key, severity, reply)
                        st.session_state.last_result = {
                            "confession": confession, "reply": reply, "points": points,
                            "total": new_total, "rank": new_rank, "circle": circle_index(new_total)
                        }
                        st.rerun()
                except Exception as e:
                    st.error(f"AI या voice processing में दिक्कत आई: {e}")
        result = st.session_state.get("last_result")
        if result:
            st.divider()
            st.markdown("### 👑 यमराज का फैसला")
            with st.container(border=True):
                st.caption("तुमने कहा")
                st.write(f"“{result['confession']}”")
                st.markdown("#### 💀 यमराज का जवाब")
                st.markdown(f"**{result['reply']}**")
                a, b, c = st.columns(3)
                a.metric("पाप अंक", f"+{result['points']}")
                b.metric("कुल अंक", result["total"])
                c.metric("रैंक", f"#{result['rank']}")
                st.caption(f"अगला पड़ाव: {CIRCLES[result['circle']][1]}")
                if voice_on:
                    try:
                        st.audio(make_voice(result["reply"]), format="audio/mp3", autoplay=False)
                        st.caption("🔊 हिंदी voice-over — Play दबाकर सुनो।")
                    except Exception:
                        st.caption("Voice-over अभी उपलब्ध नहीं है; जवाब स्क्रीन पर पढ़ सकते हो।")
                st.download_button("📜 अपना नरक प्रमाणपत्र डाउनलोड करो",
                    certificate_html(current_player["name"], result["total"], result["rank"], CIRCLES[result["circle"]][1]),
                    file_name="narak-certificate.html", mime="text/html")
            if st.button("अगली बात कबूल करो"):
                st.session_state.pop("last_result", None)
                st.rerun()
        st.markdown("### 🗣️ दरबार की पिछली बातचीत")
        for item in player_history(pid, limit=4):
            with st.expander(f"तुम: {item['confession'][:65]}…  ·  +{item['score']} अंक"):
                st.write("**यमराज:**", item["ai_reply"])
        if st.button("🚪 इस खिलाड़ी से बाहर निकलो"):
            st.session_state.pop("player_id", None)
            st.session_state.pop("last_result", None)
            st.rerun()

elif page == "🏆 लाइव लीडरबोर्ड":
    st.markdown("### 🏆 कॉलेज के सबसे बड़े पापी")
    with db() as con:
        players = con.execute("SELECT name,total FROM players ORDER BY total DESC, id ASC LIMIT 20").fetchall()
        stats = con.execute("SELECT COUNT(*) p,(SELECT COUNT(*) FROM confessions) c FROM players").fetchone()
        recent = con.execute("""SELECT p.name,c.confession,c.score,c.ts FROM confessions c
                                JOIN players p ON p.id=c.player_id ORDER BY c.id DESC LIMIT 12""").fetchall()
    a,b,c = st.columns(3)
    a.metric("कुल खिलाड़ी", stats["p"])
    b.metric("कुल कबूलनामे", stats["c"])
    c.metric("नरक के घेरे", len(CIRCLES))
    if players:
        st.dataframe([{"रैंक":i+1,"खिलाड़ी":p["name"],"पाप अंक":p["total"],"घेरा":CIRCLES[circle_index(p["total"])][1]}
                      for i,p in enumerate(players)], hide_index=True, use_container_width=True)
    else:
        st.info("अभी दरबार खाली है। पहला कबूलनामा दर्ज करो!")
    st.markdown("### 📡 हाल के कबूलनामे")
    for r in recent:
        st.markdown(f"**{r['name']}** — {r['confession']}  <span class='small-muted'>+{r['score']} अंक</span>", unsafe_allow_html=True)

else:
    st.markdown("### 🎮 कैसे खेलें?")
    st.markdown("""
    1. अपना नाम डालकर दरबार में प्रवेश करो।
    2. माइक से हिंदी में बोलो या टेक्स्ट लिखो कि तुमने क्या किया।
    3. AI तुम्हारी बात समझकर उसी के हिसाब से नया roast बनाएगा।
    4. हर कबूलनामे पर पाप अंक मिलेंगे और तुम्हारा नरक-घेरा बदलेगा।
    5. हिंदी voice-over सुनो और लीडरबोर्ड पर अपनी रैंक देखो।
    """)
    st.warning("माइक से बोलने के लिए ब्राउज़र में Microphone permission Allow करनी होगी। AI voice transcription और जवाब के लिए इंटरनेट और GROQ_API_KEY चाहिए।")
    st.markdown("### 🎭 उदाहरण")
    st.markdown("""
    **स्टूडेंट:** “मैंने ग्रुप प्रोजेक्ट में कुछ नहीं किया, लेकिन नाम सबसे ऊपर लिखवाया।”

    **यमराज:** “कमाल है! मेहनत में zero, credit में hero। चित्रगुप्त ने तुम्हारे लिए अलग से 'कॉपी-पेस्ट का CEO' वाला सिंहासन मंगवाया है!”
    """)

st.divider()
st.markdown("<div class='small-muted'>नरक.exe · कॉलेज एग्ज़िबिशन एडिशन · मज़ाक सिर्फ़ मनोरंजन के लिए है।</div>", unsafe_allow_html=True)
