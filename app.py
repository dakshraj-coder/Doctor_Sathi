import re
import sqlite3
import uuid
from datetime import datetime
from io import BytesIO
from pathlib import Path

import streamlit as st
import speech_recognition as sr

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "doctor_saathi.db"

LANGUAGES = {
    "English": {"code": "en-IN", "greeting": "Hello! Tell me how I can help with your healthcare request."},
    "తెలుగు": {"code": "te-IN", "greeting": "నమస్కారం! మీ ఆరోగ్య సేవ అభ్యర్థనను చెప్పండి."},
    "हिन्दी": {"code": "hi-IN", "greeting": "नमस्ते! अपनी स्वास्थ्य सेवा की आवश्यकता बताइए।"},
}

COPY = {
    "English": {
        "tagline": "A voice-first assistant for requesting healthcare services",
        "choose": "Choose your language",
        "voice": "Record your request",
        "type": "Or type your request",
        "placeholder": "Example: I need a doctor appointment",
        "transcript": "Review your request",
        "confirm": "Confirm and save request",
        "history": "Recent requests",
        "empty": "No requests saved yet.",
        "saved": "Your request has been saved on this device.",
        "privacy": "Privacy: this demo stores requests in a local SQLite database. Speech recognition is processed by Google's online recognition service; do not enter sensitive medical details.",
        "unsupported": "No audio was recorded. Please try again or type your request.",
        "error": "I couldn't transcribe that recording. Check your internet connection, speak clearly, or type your request.",
        "delete": "Delete history",
    },
    "తెలుగు": {
        "tagline": "ఆరోగ్య సేవలను కోరడానికి వాయిస్ ఆధారిత సహాయకుడు",
        "choose": "మీ భాషను ఎంచుకోండి",
        "voice": "మీ అభ్యర్థనను రికార్డ్ చేయండి",
        "type": "లేదా మీ అభ్యర్థనను టైప్ చేయండి",
        "placeholder": "ఉదాహరణ: నాకు డాక్టర్ అపాయింట్‌మెంట్ కావాలి",
        "transcript": "మీ అభ్యర్థనను పరిశీలించండి",
        "confirm": "నిర్ధారించి అభ్యర్థనను సేవ్ చేయండి",
        "history": "ఇటీవలి అభ్యర్థనలు",
        "empty": "ఇంకా అభ్యర్థనలు సేవ్ కాలేదు.",
        "saved": "మీ అభ్యర్థన ఈ పరికరంలో సేవ్ చేయబడింది.",
        "privacy": "గోప్యత: ఈ డెమో అభ్యర్థనలను స్థానిక SQLite డేటాబేస్‌లో నిల్వ చేస్తుంది. వాయిస్ గుర్తింపు Google ఆన్‌లైన్ సేవ ద్వారా జరుగుతుంది; సున్నితమైన వైద్య వివరాలను నమోదు చేయవద్దు.",
        "unsupported": "ఆడియో రికార్డ్ కాలేదు. మళ్లీ ప్రయత్నించండి లేదా టైప్ చేయండి.",
        "error": "రికార్డింగ్‌ను టెక్స్ట్‌గా మార్చలేకపోయాను. ఇంటర్నెట్‌ను తనిఖీ చేసి మళ్లీ ప్రయత్నించండి లేదా టైప్ చేయండి.",
        "delete": "చరిత్రను తొలగించండి",
    },
    "हिन्दी": {
        "tagline": "स्वास्थ्य सेवाओं का अनुरोध करने के लिए आवाज़-आधारित सहायक",
        "choose": "अपनी भाषा चुनें",
        "voice": "अपना अनुरोध रिकॉर्ड करें",
        "type": "या अपना अनुरोध लिखें",
        "placeholder": "उदाहरण: मुझे डॉक्टर की अपॉइंटमेंट चाहिए",
        "transcript": "अपने अनुरोध की समीक्षा करें",
        "confirm": "पुष्टि करें और अनुरोध सेव करें",
        "history": "हाल के अनुरोध",
        "empty": "अभी तक कोई अनुरोध सेव नहीं किया गया है।",
        "saved": "आपका अनुरोध इस डिवाइस पर सेव हो गया है।",
        "privacy": "गोपनीयता: यह डेमो अनुरोधों को स्थानीय SQLite डेटाबेस में सेव करता है। वॉइस पहचान Google की ऑनलाइन सेवा से होती है; संवेदनशील चिकित्सा जानकारी न डालें।",
        "unsupported": "ऑडियो रिकॉर्ड नहीं हुआ। फिर कोशिश करें या टाइप करें।",
        "error": "रिकॉर्डिंग को टेक्स्ट में नहीं बदल सका। इंटरनेट जांचें, स्पष्ट बोलें या टाइप करें।",
        "delete": "इतिहास मिटाएँ",
    },
}

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                language TEXT NOT NULL,
                category TEXT NOT NULL,
                transcript TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Received'
            )
        """)

def classify_request(text):
    value = text.lower()
    appointment_terms = [
        "appointment", "book a doctor", "see a doctor", "doctor visit",
        "అపాయింట్మెంట్", "డాక్టర్", "వైద్యుడు", "డాక్టర్‌ను కలవాలి",
        "अपॉइंटमेंट", "डॉक्टर", "चिकित्सक", "डॉक्टर को दिखाना",
    ]
    followup_terms = [
        "follow up", "follow-up", "review", "checkup", "check-up",
        "ఫాలో అప్", "మళ్లీ చూపించ", "తిరిగి",
        "फॉलो अप", "दोबारा", "जांच",
    ]
    if any(term in value for term in followup_terms):
        return "Follow-up request"
    if any(term in value for term in appointment_terms):
        return "Doctor appointment request"
    return "General healthcare request"

def transcribe_audio(audio_bytes, language_code):
    recognizer = sr.Recognizer()
    with sr.AudioFile(BytesIO(audio_bytes)) as source:
        audio = recognizer.record(source)
    return recognizer.recognize_google(audio, language=language_code)

def save_request(language, transcript):
    request_id = "DS-" + uuid.uuid4().hex[:8].upper()
    created_at = datetime.now().astimezone().strftime("%d %b %Y, %I:%M %p %Z")
    category = classify_request(transcript)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO requests (id, created_at, language, category, transcript) VALUES (?, ?, ?, ?, ?)",
            (request_id, created_at, language, category, transcript.strip()),
        )
    return request_id, category

def submit_request_callback():
    transcript = st.session_state.request_text.strip()

    if not transcript:
        return

    request_id, category = save_request(language_name, transcript)

    st.session_state.notice = (
        f"{labels['saved']} Request ID: {request_id} | "
        f"Request type: {category}"
    )

    st.session_state.request_text = ""

def load_requests():
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT id, created_at, language, category, transcript, status FROM requests ORDER BY rowid DESC LIMIT 20"
        ).fetchall()

st.set_page_config(page_title="DoctorSaathi", page_icon="🩺", layout="centered")



st.markdown("""
<style>

/* ===== SIMPLE CREAM & BLACK THEME ===== */

.stApp {
    background-color: #FAF9F6 !important;
    color: #000000 !important;
}

/* All text black */
.stApp p,
.stApp label,
.stApp li,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp span,
.stApp div,
[data-testid="stMarkdownContainer"] {
    color: #000000 !important;
}

/* Main heading section */
.hero {
    background: #FAF9F6;
    padding: 20px 0;
    border-radius: 0;
    margin-bottom: 15px;
    box-shadow: none;
}

.hero h1,
.hero p {
    color: #000000 !important;
}

/* Headings */
.stApp h2,
.stApp h3 {
    background: transparent !important;
    color: #000000 !important;
    padding: 5px 0;
}

/* Text area */
.stTextArea textarea {
    background-color: #FFFFFF !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
}

/* Dropdown */
.stSelectbox div[data-baseweb="select"] {
    background-color: #FFFFFF !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
}

/* Buttons */
.stButton button {
    background-color: #000000 !important;
    color: #FFFFFF !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    font-weight: 500;
}

/* Ensure all button text stays white */
.stButton button p,
.stButton button span,
.stButton button div {
    color: #FFFFFF !important;
}

/* Button hover */
.stButton button:hover {
    background-color: #333333 !important;
    color: #FFFFFF !important;
}

.stButton button:hover p,
.stButton button:hover span,
.stButton button:hover div {
    color: #FFFFFF !important;
}

/* Expanders */
[data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
}

/* Focus */
/* Placeholder text inside the request box */
.stTextArea textarea::placeholder {
    color: #777777 !important;
    opacity: 1 !important;
}

/* Dividers */
hr {
    border-color: #D6D3CE !important;
}

/* Remove excessive decorative effects */
.hero {
    box-shadow: none !important;
}

</style>
""", unsafe_allow_html=True)


init_db()
if "request_text" not in st.session_state:
    st.session_state.request_text = ""

if "clear_request_text" not in st.session_state:
    st.session_state.clear_request_text = False

if "notice" not in st.session_state:
    st.session_state.notice = ""

# Clear the widget BEFORE it is created
if st.session_state.clear_request_text:
    st.session_state.request_text = ""
    st.session_state.clear_request_text = False

st.markdown("""
<div class="hero">
    <h1>🩺 DoctorSaathi</h1>
    <p>Your voice. Your language. Better access to healthcare.</p>
</div>
""", unsafe_allow_html=True)
st.write("")

language_name = st.selectbox("Choose your language / భాష ఎంచుకోండి / भाषा चुनें", list(LANGUAGES.keys()))
language_code = LANGUAGES[language_name]["code"]
labels = COPY[language_name]

st.caption(labels["tagline"])
st.subheader(labels["voice"])
st.caption("Speak naturally. You can review the transcript before saving it.")

audio_value = st.audio_input("Tap to record", key="audio_input")

col1, col2 = st.columns([1, 1])

with col1:
    transcribe_clicked = st.button(
        "🎙️ Transcribe recording",
        type="primary",
        use_container_width=True
    )

with col2:
    clear_clicked = st.button(
        "Clear draft",
        use_container_width=True
    )

if clear_clicked:
    st.session_state.request_text = ""
    st.session_state.notice = ""
    st.rerun()

if transcribe_clicked:
    if audio_value is None:
        st.warning(labels["unsupported"])
    else:
        try:
            with st.spinner("Transcribing speech…"):
                transcript = transcribe_audio(
                    audio_value.getvalue(),
                    language_code
                )

            st.session_state.request_text = transcript.strip()
            st.success("Speech successfully converted to text!")

        except sr.UnknownValueError:
            st.error(
                "I couldn't understand the recording. "
                "Please speak clearly and try again."
            )

        except sr.RequestError as exc:
            st.error(f"Speech recognition service error: {exc}")

        except Exception as exc:
            st.error(f"Audio processing failed: {exc}")

st.divider()
st.subheader(labels["type"])

typed = st.text_area(
    labels["transcript"],
    placeholder=labels["placeholder"],
    height=120,
    key="request_text"
)

st.divider()
st.caption(labels["privacy"])
st.caption("Important: DoctorSaathi is a prototype for capturing service requests. It does not diagnose, prescribe treatment, contact a hospital, or confirm a real appointment. For urgent medical help, contact local emergency services.")

if st.session_state.notice:
    st.success(st.session_state.notice)

st.button(
    labels["confirm"],
    type="primary",
    use_container_width=True,
    disabled=not st.session_state.request_text.strip(),
    on_click=submit_request_callback
)