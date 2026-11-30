"""नरक.exe | यमराज का दरबार (Streamlit app)
Single-file app: SQLite backend, scoring engine, live leaderboard, Hindi/Marathi voice-over (gTTS)."""
import html
import io
import os
import sqlite3
import tempfile
import time
from datetime import datetime

import streamlit as st
from gtts import gTTS

st.set_page_config(page_title="नरक.exe", page_icon="💀", layout="wide")

# ---------------------------------------------------------------- DATA
# Each sin: key, weight, Hindi label, Marathi label
SINS = [
    ("assignment", 20, "असाइनमेंट कॉपी किया", "असाइनमेंट कॉपी केलं"),
    ("proxy", 30, "प्रॉक्सी अटेंडेंस लगाई", "प्रॉक्सी अटेंडन्स लावली"),
    ("code", 18, "स्टैक ओवरफ्लो से कोड कॉपी किया", "स्टॅक ओव्हरफ्लोवरून कोड कॉपी केला"),
    ("bunk", 10, "सुबह 8 बजे की क्लास बंक की", "सकाळी 8 ची क्लास बंक केली"),
    ("sleep", 8, "सर के लेक्चर में सो गया", "सरांच्या लेक्चरमध्ये झोपलो"),
    ("group", 25, "ग्रुप प्रोजेक्ट में कुछ नहीं किया", "ग्रुप प्रोजेक्टमध्ये काहीच केलं नाही"),
    ("cram", 12, "एग्ज़ाम से एक रात पहले पूरा सिलेबस खोला", "परीक्षेआधी एका रात्रीत सगळा सिलेबस उघडला"),
    ("mess", 10, "मेस का खाना बर्बाद किया", "मेसचं जेवण वाया घालवलं"),
    ("charger", 15, "दोस्त का चार्जर घर ले गया", "मित्राचा चार्जर घरी घेऊन गेलो"),
    ("tiffin", 16, "दोस्त का टिफ़िन चुरा लिया", "मित्राचा डबा चोरला"),
    ("viva", 22, "वाइवा में ब्लफ़ मारा", "व्हायवामध्ये ब्लफ मारला"),
    ("tomorrow", 14, "'भाई कल पक्का आऊँगा' बोलकर नहीं आया", "'उद्या नक्की येतो' म्हणून आलो नाही"),
]
SIN = {s[0]: s for s in SINS}

# Circles of hell: (min score, Hindi name, Marathi name, Hindi punishments, Marathi punishments)
CIRCLES = [
    (0, "लिम्बो (वेटिंग रूम)", "लिम्बो (वेटिंग रूम)",
     ["आज की चाय तुम्हारी तरफ़ से।", "कल की अटेंडेंस शीट तुम भरोगे।"],
     ["आजचा चहा तुझ्याकडून.", "उद्याची अटेंडन्स शीट तू भरशील."]),
    (30, "दूसरा घेरा: टालमटोल", "दुसरे वर्तुळ: चालढकल",
     ["7 दिन तक अलार्म टोन होगी, उठ जा भाई।", "डेडलाइन से एक घंटा पहले सबमिट करना होगा, बिना घबराए।"],
     ["7 दिवस अलार्म टोन असेल, उठ रे भावा.", "डेडलाइनच्या एक तास आधी सबमिट करावं लागेल, न घाबरता."]),
    (80, "तीसरा घेरा: पेटूपन", "तिसरे वर्तुळ: खादाडपणा",
     ["7 दिन तक सिर्फ़ मेस का खाना।", "कैंटीन का सबसे पुराना समोसा तुम्हारा।"],
     ["7 दिवस फक्त मेसचं जेवण.", "कॅन्टीनचा सगळ्यात जुना समोसा तुझा."]),
    (150, "चौथा घेरा: नक़ल", "चौथे वर्तुळ: कॉपी",
     ["अगले एग्ज़ाम में सिर्फ़ अपना दिमाग़, कोई चिट नहीं।", "पूरा लैब रिकॉर्ड हाथ से, 3 बार लिखना है।"],
     ["पुढच्या परीक्षेत फक्त स्वतःचं डोकं, चिठ्ठी नाही.", "संपूर्ण लॅब रेकॉर्ड हाताने, 3 वेळा लिहायचं."]),
    (250, "पाँचवाँ घेरा: ग्रुप प्रोजेक्ट का क्रोध", "पाचवे वर्तुळ: ग्रुप प्रोजेक्टचा राग",
     ["अगला ग्रुप प्रोजेक्ट तुम अकेले करोगे।", "40 स्लाइड की पीपीटी, फ़ॉन्ट कॉमिक सैंस।"],
     ["पुढचा ग्रुप प्रोजेक्ट तू एकट्याने करशील.", "40 स्लाइडची पीपीटी, फॉन्ट कॉमिक सॅन्स."]),
    (380, "नौवाँ घेरा: यमराज का निजी दरबार", "नववे वर्तुळ: यमराजाचा खास दरबार",
     ["सर के सामने 5 मिनट लाइव कोड समझाओ।", "हॉस्टल के सब दोस्तों को ट्रीट, बिल तुम्हारा।"],
     ["सरांसमोर 5 मिनिटं लाइव्ह कोड समजावून सांग.", "हॉस्टेलच्या सगळ्या मित्रांना ट्रीट, बिल तुझं."]),
]
MAX_DEPTH = CIRCLES[-1][0]

BAD_WORDS = ["fuck", "shit", "bitch", "madarchod", "bhenchod", "chutiya", "bhosd", "gandu", "randi",
             "मादरचोद", "भेनचोद", "चूतिया", "भोसड", "गांडू", "रंडी"]

T = {
    "hi": dict(
        title="नरक.exe", sub="यमराज के दरबार में आपका स्वागत है। अपने पाप बताओ, अंक पाओ, और देखो कितने नीचे जाते हो।",
        name_label="अपना नाम बताओ (2 से 24 अक्षर)", enter="दरबार में प्रवेश करो", sin_label="कौन सा पाप किया?",
        sev_label="पाप कितना बड़ा था? (1 = छोटा, 5 = महापाप)", note_label="कुछ कहना है? (वैकल्पिक)", confess="कबूल करो",
        verdict="यमराज का फ़ैसला", pts="पाप अंक", total="कुल", rank="रैंक", pun="सज़ा",
        repeat="बार-बार का पापी: बोनस अंक!", cert="नरक प्रमाणपत्र डाउनलोड करो", again="और कबूल करो",
        board="नरक की लीडरबोर्ड", live="लाइव कबूलनामे", empty="अभी कोई पापी नहीं आया।",
        cool="बहुत तेज़ कबूल कर रहे हो। कुछ सेकंड रुककर फिर कोशिश करो।",
        bad_name="नाम 2 से 24 अक्षर का रखो, और साफ़ भाषा में।", bad_note="नोट में गाली है। साफ़ भाषा में लिखो।",
        gone="तुम्हारा सत्र खत्म हो गया। नाम डालकर फिर शुरू करो।", boom="क़यामत! सब कुछ रीसेट हो गया।",
        players="पापी", confs="कबूलनामे", common="सबसे आम पाप", name_col="नाम", score_col="अंक", circle_col="घेरा",
        voice="यमराज की आवाज़", voice_fail="आवाज़ अभी नहीं बन पाई। इंटरनेट जाँचो।", mode_game="खेल", mode_board="प्रोजेक्टर बोर्ड",
        lang="भाषा", admin="एडमिन", apoc="क़यामत बटन (सब रीसेट)", key="एडमिन पासवर्ड", wrong="पासवर्ड ग़लत है।",
        done="सब रीसेट हो गया।", paapi="पापी", date="तारीख़", scan="अपना पाप कबूल करने के लिए क्यूआर स्कैन करो।",
    ),
    "mr": dict(
        title="नरक.exe", sub="यमराजाच्या दरबारात आपलं स्वागत आहे. तुमची पापं सांगा, गुण मिळवा आणि बघा किती खाली जाता.",
        name_label="तुमचं नाव सांगा (2 ते 24 अक्षरं)", enter="दरबारात प्रवेश करा", sin_label="कोणतं पाप केलंत?",
        sev_label="पाप किती मोठं होतं? (1 = छोटं, 5 = महापाप)", note_label="काही सांगायचंय? (ऐच्छिक)", confess="कबूल करा",
        verdict="यमराजाचा निर्णय", pts="पाप गुण", total="एकूण", rank="क्रमांक", pun="शिक्षा",
        repeat="पुन्हा पुन्हा पाप करणारा: बोनस गुण!", cert="नरक प्रमाणपत्र डाउनलोड करा", again="आणखी कबूल करा",
        board="नरकाचा लीडरबोर्ड", live="थेट कबुलीजबाब", empty="अजून कोणी पापी आलेला नाही.",
        cool="खूप वेगाने कबूल करताय. काही सेकंद थांबून पुन्हा प्रयत्न करा.",
        bad_name="नाव 2 ते 24 अक्षरांचं ठेवा आणि स्वच्छ भाषेत.", bad_note="नोटमध्ये शिवी आहे. स्वच्छ भाषेत लिहा.",
        gone="तुमचं सत्र संपलं. नाव टाकून पुन्हा सुरू करा.", boom="प्रलय! सगळं रीसेट झालं.",
        players="पापी", confs="कबुलीजबाब", common="सर्वात सामान्य पाप", name_col="नाव", score_col="गुण", circle_col="वर्तुळ",
        voice="यमराजाचा आवाज", voice_fail="आवाज आत्ता तयार होऊ शकला नाही. इंटरनेट तपासा.", mode_game="खेळ", mode_board="प्रोजेक्टर बोर्ड",
        lang="भाषा", admin="अ‍ॅडमिन", apoc="प्रलय बटण (सगळं रीसेट)", key="अ‍ॅडमिन पासवर्ड", wrong="पासवर्ड चुकीचा आहे.",
        done="सगळं रीसेट झालं.", paapi="पापी", date="तारीख", scan="तुमचं पाप कबूल करण्यासाठी क्यूआर स्कॅन करा.",
    ),
}

# ---------------------------------------------------------------- BACKEND
DB_PATH = os.path.join(tempfile.gettempdir(), "narak.db")


def q(sql, args=(), write=False):
    con = sqlite3.connect(DB_PATH, timeout=10)
    try:
        con.row_factory = sqlite3.Row
        rows = con.execute(sql, args).fetchall()
        if write:
            con.commit()
        return rows
    finally:
        con.close()


@st.cache_resource
def init_db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS players(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, total INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS confessions(id INTEGER PRIMARY KEY AUTOINCREMENT, player_id INTEGER NOT NULL,
            sin_key TEXT NOT NULL, severity INTEGER NOT NULL, score INTEGER NOT NULL, note TEXT, ts REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_pc ON confessions(player_id, sin_key);
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v REAL);
    """)
    con.commit()
    con.close()
    return True


def has_profanity(text):
    t = text.lower()
    return any(w in t for w in BAD_WORDS)


def compute_score(weight, severity, repeats):
    """Sin Scoring Engine: weight x severity factor x repeat-offender multiplier."""
    return round(weight * (0.6 + 0.2 * severity) * (1 + 0.25 * min(repeats, 5)))


def circle_index(total):
    idx = 0
    for i, c in enumerate(CIRCLES):
        if total >= c[0]:
            idx = i
    return idx


def create_player(name):
    con = sqlite3.connect(DB_PATH, timeout=10)
    try:
        cur = con.execute("INSERT INTO players(name) VALUES(?)", (name,))
        con.commit()
        return cur.lastrowid  # exact id, safe with many visitors at once
    finally:
        con.close()


def player(pid):
    r = q("SELECT id, name, total FROM players WHERE id=?", (pid,))
    return r[0] if r else None


def do_confess(pid, sin_key, severity, note):
    reps = q("SELECT COUNT(*) AS c FROM confessions WHERE player_id=? AND sin_key=?", (pid, sin_key))[0]["c"]
    gained = compute_score(SIN[sin_key][1], severity, reps)
    q("INSERT INTO confessions(player_id,sin_key,severity,score,note,ts) VALUES(?,?,?,?,?,?)",
      (pid, sin_key, severity, gained, note or None, time.time()), write=True)
    q("UPDATE players SET total = total + ? WHERE id=?", (gained, pid), write=True)
    total = q("SELECT total FROM players WHERE id=?", (pid,))[0]["total"]
    rank = q("SELECT COUNT(*) + 1 AS r FROM players WHERE total > ?", (total,))[0]["r"]
    ci = circle_index(total)
    return dict(sin=sin_key, gained=gained, total=total, rank=rank, repeat=reps > 0,
                circle=ci, pun=int(time.time() * 1000) % len(CIRCLES[ci][3]), played=False)


def lab(sin_key, lang):
    return SIN[sin_key][2 if lang == "hi" else 3]


def cname(ci, lang):
    return CIRCLES[ci][1 if lang == "hi" else 2]


def punish(ci, pi, lang):
    return CIRCLES[ci][3 if lang == "hi" else 4][pi]


# ---------------------------------------------------------------- VOICE-OVER (Hindi / Marathi only)
@st.cache_data(show_spinner=False, max_entries=300)
def tts(text, lang):
    buf = io.BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(buf)
    return buf.getvalue()


def voice_script(v, name, lang):
    sin, circ, pun = lab(v["sin"], lang), cname(v["circle"], lang), punish(v["circle"], v["pun"], lang)
    if lang == "hi":
        return (f"{name}, यमराज का फ़ैसला सुनो। तुमने यह पाप किया: {sin}। तुम्हें {v['gained']} पाप अंक मिले। "
                f"अब तुम {circ} में हो। तुम्हारा रैंक {v['rank']} है। सज़ा सुनो: {pun}")
    return (f"{name}, यमराजाचा निर्णय ऐका. तुम्ही हे पाप केलं: {sin}. तुम्हाला {v['gained']} पाप गुण मिळाले. "
            f"आता तुम्ही {circ} मध्ये आहात. तुमचा क्रमांक {v['rank']} आहे. शिक्षा ऐका: {pun}")


def certificate_html(name, v, lang):
    t = T[lang]
    return f"""<!doctype html><html lang="{lang}"><meta charset="utf-8"><title>{t['title']}</title>
<body style="font-family:sans-serif;background:#fff;padding:40px">
<div style="border:6px double #a00;padding:40px;max-width:700px;margin:auto;text-align:center">
<h1 style="color:#a00;margin:0">{t['title']}</h1><h2>{t['verdict']}</h2>
<p style="font-size:22px">{t['paapi']}: <b>{html.escape(name)}</b></p>
<p style="font-size:26px;color:#a00"><b>{cname(v['circle'], lang)}</b></p>
<p>{t['pts']}: {v['gained']} | {t['total']}: {v['total']} | {t['rank']}: #{v['rank']}</p>
<p style="font-size:20px">{t['pun']}: {punish(v['circle'], v['pun'], lang)}</p>
<p>{t['date']}: {datetime.now().strftime('%d-%m-%Y')}</p></div></body></html>"""


# ---------------------------------------------------------------- UI
init_db()
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;700&family=Yatra+One&display=swap');
html, body, [class*="css"] { font-family: 'Mukta', sans-serif; }
h1, h2, h3 { font-family: 'Yatra One', serif !important; font-weight: 400 !important; }
h1 { color: #ff5a1f; font-size: 3.2rem !important; }
</style>""", unsafe_allow_html=True)

with st.sidebar:
    lang_label = st.radio("भाषा", ["हिंदी", "मराठी"], key="lang_label")
    lang = "hi" if lang_label == "हिंदी" else "mr"
    t = T[lang]
    default_mode = 1 if st.query_params.get("view") == "board" else 0
    mode = st.radio("📺", ["game", "board"], index=default_mode, format_func=lambda m: t["mode_game"] if m == "game" else t["mode_board"])
    with st.expander(t["admin"]):
        key_in = st.text_input(t["key"], type="password")
        if st.button(t["apoc"]):
            try:
                admin_key = st.secrets["ADMIN_KEY"]
            except Exception:
                admin_key = os.environ.get("ADMIN_KEY", "admin")
            if key_in == admin_key:
                q("DELETE FROM confessions", write=True)
                q("DELETE FROM players", write=True)
                q("INSERT OR REPLACE INTO meta(k, v) VALUES('apocalypse', ?)", (time.time(),), write=True)
                st.success(t["done"])
            else:
                st.error(t["wrong"])


def game():
    st.title(t["title"])
    st.caption(t["sub"])
    pid = st.session_state.get("pid")
    me = player(pid) if pid else None
    if pid and not me:  # wiped by Apocalypse
        for k in ("pid", "verdict"):
            st.session_state.pop(k, None)
        st.warning(t["gone"])
        pid = None

    if not me:
        name = st.text_input(t["name_label"], max_chars=24)
        if st.button(t["enter"], type="primary"):
            name = name.strip()
            if not (2 <= len(name) <= 24) or has_profanity(name):
                st.error(t["bad_name"])
            else:
                st.session_state["pid"] = create_player(name)
                st.rerun()
        return

    ci = circle_index(me["total"])
    st.progress(min(1.0, me["total"] / MAX_DEPTH), text=f"{cname(ci, lang)} | {me['total']}")

    v = st.session_state.get("verdict")
    if v:
        st.header(t["verdict"])
        st.subheader(cname(v["circle"], lang))
        st.write(f"**{t['pts']}:** +{v['gained']} | **{t['total']}:** {v['total']} | **{t['rank']}:** #{v['rank']}")
        if v["repeat"]:
            st.warning(t["repeat"])
        st.info(f"**{t['pun']}:** {punish(v['circle'], v['pun'], lang)}")
        st.text(f"{t['paapi']}: {me['name']}")
        try:
            audio = tts(voice_script(v, me["name"], lang), lang)
            st.caption(t["voice"])
            st.audio(audio, format="audio/mp3", autoplay=not v["played"])
            v["played"] = True
        except Exception:
            st.caption(t["voice_fail"])
        c1, c2 = st.columns(2)
        c1.download_button(t["cert"], certificate_html(me["name"], v, lang), file_name="narak-certificate.html", mime="text/html")
        if c2.button(t["again"]):
            st.session_state.pop("verdict", None)
            st.rerun()
        return

    sin_key = st.radio(t["sin_label"], [s[0] for s in SINS], format_func=lambda k: f"{lab(k, lang)}  ({SIN[k][1]})")
    severity = st.slider(t["sev_label"], 1, 5, 3)
    note = st.text_input(t["note_label"], max_chars=80)
    if st.button(t["confess"], type="primary"):
        if time.time() - st.session_state.get("last", 0) < 4:   # rate limiting
            st.error(t["cool"])
        elif has_profanity(note):
            st.error(t["bad_note"])
        else:
            st.session_state["last"] = time.time()
            st.session_state["verdict"] = do_confess(me["id"], sin_key, severity, note.strip())
            st.rerun()


@st.fragment(run_every=3)
def board():
    st.title(t["board"])
    ap = q("SELECT v FROM meta WHERE k='apocalypse'")
    if ap and time.time() - ap[0]["v"] < 8:
        st.error(t["boom"])
    stats = q("SELECT (SELECT COUNT(*) FROM players) AS p, (SELECT COUNT(*) FROM confessions) AS c")[0]
    top_sin = q("SELECT sin_key, COUNT(*) AS n FROM confessions GROUP BY sin_key ORDER BY n DESC LIMIT 1")
    c1, c2, c3 = st.columns(3)
    c1.metric(t["players"], stats["p"])
    c2.metric(t["confs"], stats["c"])
    c3.metric(t["common"], lab(top_sin[0]["sin_key"], lang) if top_sin else "-")

    left, right = st.columns([3, 2])
    with left:
        rows = q("SELECT name, total FROM players WHERE total > 0 ORDER BY total DESC, id ASC LIMIT 10")
        if rows:
            st.dataframe(
                [{"#": i + 1, t["name_col"]: r["name"], t["score_col"]: r["total"], t["circle_col"]: cname(circle_index(r["total"]), lang)}
                 for i, r in enumerate(rows)],
                hide_index=True, use_container_width=True)
        else:
            st.info(t["empty"])
        st.caption(t["scan"])
    with right:
        st.subheader(t["live"])
        feed = q("SELECT p.name, c.sin_key, c.score FROM confessions c JOIN players p ON p.id=c.player_id ORDER BY c.id DESC LIMIT 12")
        for r in feed:
            st.text(f"{r['name']}: {lab(r['sin_key'], lang)} (+{r['score']})")


game() if mode == "game" else board()
