# MIRA – Medical Intelligence Robotic Automation

A health prediction web application built with **Python + Streamlit + Gemini AI**, developed as part of the Junior AI/ML Developer application task for Gokul Infocare.

---

## 🧠 What It Does

MIRA collects patient blood test data (Glucose, Haemoglobin, Cholesterol) and uses the **Google Gemini AI API** to generate an intelligent health risk assessment in the **Remarks** field.

---

## ✨ Features

- ✅ **CRUD Operations** – Create, Read, Update, Delete patient records
- ✅ **AI/ML API Integration** – Gemini 1.5 Flash generates health risk remarks
- ✅ **Input Validation** – Email format, no future DOB, numeric blood values
- ✅ **Persistent Storage** – SQLite database
- ✅ **Clean UI** – Dark-themed dashboard with search, metrics, and colour-coded risk badges
- ✅ **Secure** – API key entered at runtime (never hardcoded)

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit (Python-based web UI) |
| Backend | Python 3.10+ |
| Database | SQLite (via Python `sqlite3`) |
| AI/ML API | Google Gemini 1.5 Flash |

---

## 🚀 How to Run Locally

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/mira-health-app.git
cd mira-health-app
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Get a free Gemini API key
- Visit https://aistudio.google.com/app/apikey
- Create a free API key (no credit card needed)

### 4. Run the app
```bash
streamlit run app.py
```

### 5. Enter your API key
- Paste your Gemini API key in the sidebar when the app opens

---

## 📁 Project Structure

```
mira-health-app/
├── app.py               # Main Streamlit application
├── requirements.txt     # Python dependencies
├── .gitignore           # Excludes DB, secrets, venv
└── README.md            # This file
```

---

## 🔐 Security Notes

- API keys are **never hardcoded** — entered at runtime via the sidebar
- Patient database (`.db` file) is excluded from version control via `.gitignore`
- No sensitive data is committed to GitHub

---

## 👩‍💻 Developer

**Hajira Kulsum**  
B.E. Information Science & Engineering, HKBK College of Engineering (VTU)  
[LinkedIn](https://linkedin.com/in/hajira-kulsum257) · [GitHub](https://github.com/Hajirakulsum003)
