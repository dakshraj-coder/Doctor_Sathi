# DoctorSaathi — Python Edition

A voice-first multilingual healthcare request-capture prototype built with **Python and Streamlit**.

## Features

- Language selection: English (`en-IN`), Telugu (`te-IN`), Hindi (`hi-IN`)
- Browser microphone recording using Streamlit's audio input
- Speech-to-text transcription through SpeechRecognition's Google Web Speech recognition endpoint
- Typed input fallback
- Basic request classification (appointment, follow-up, general healthcare)
- Editable transcript review before confirmation
- Request ID generation
- Local request history stored in SQLite
- No API key is required for this prototype

## Requirements

- Python 3.10 or newer
- Internet connection for Google speech recognition
- A recent version of Chrome, Edge, or another browser that supports microphone capture
- Microphone permission

## Run on macOS

Open Terminal and go to the project folder:

```bash
cd ~/Downloads/doctor-saathi-python
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`. Open it in your browser.

## Run on Windows

```powershell
cd $HOME\Downloads\doctor-saathi-python
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

## How to demo

1. Start the app.
2. Select Telugu, Hindi, or English.
3. Record a short request, for example:
   - Telugu: `నాకు డాక్టర్ అపాయింట్మెంట్ కావాలి`
   - Hindi: `मुझे डॉक्टर की अपॉइंटमेंट चाहिए`
   - English: `I need a doctor appointment`
4. Click **Transcribe recording**.
5. Review or edit the transcript.
6. Click **Confirm and save request**.
7. Show the generated request ID and request history.

## Project structure

```text
doctor-saathi-python/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

## Privacy, limitations and responsible use

- Audio is sent to Google's online speech recognition service by the SpeechRecognition library. Do not use real patient data or sensitive medical details in this demo.
- The SQLite database is stored locally as `doctor_saathi.db` and is created automatically at first run.
- Recognition quality and language availability depend on the online service, microphone, browser, accent, and network.
- Request classification is a simple keyword-based prototype, not an AI medical system.
- Saving a request only records it in the local demo database. It does **not** book an appointment, contact a clinic, or notify a doctor.
- This project does not diagnose, prescribe, or replace professional medical advice.

## GitHub safety

The generated database and Python virtual environment are excluded through `.gitignore`. No API keys are needed or included.
