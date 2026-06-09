import streamlit as st
import sqlite3
import re
import os
import google.generativeai as genai
from datetime import date, datetime

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MIRA – Medical Intelligence",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Background */
.stApp {
    background: linear-gradient(135deg, #0f1724 0%, #162032 50%, #0f1724 100%);
    color: #e8edf5;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1520 0%, #111d2e 100%);
    border-right: 1px solid rgba(99,179,237,0.15);
}

/* Header */
.mira-header {
    background: linear-gradient(90deg, rgba(22,95,167,0.3) 0%, rgba(16,185,129,0.15) 100%);
    border: 1px solid rgba(99,179,237,0.2);
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 28px;
    display: flex;
    align-items: center;
    gap: 20px;
}

.mira-title {
    font-family: 'DM Serif Display', serif;
    font-size: 2.4rem;
    color: #63b3ed;
    margin: 0;
    letter-spacing: -0.5px;
}

.mira-subtitle {
    font-size: 0.9rem;
    color: #7fa8c9;
    margin: 4px 0 0;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

/* Cards */
.patient-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(99,179,237,0.15);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 14px;
    transition: all 0.2s;
}
.patient-card:hover {
    border-color: rgba(99,179,237,0.4);
    background: rgba(255,255,255,0.07);
}

/* Metric cards */
.metric-row {
    display: flex;
    gap: 12px;
    margin-bottom: 20px;
    flex-wrap: wrap;
}
.metric-box {
    background: rgba(99,179,237,0.08);
    border: 1px solid rgba(99,179,237,0.2);
    border-radius: 10px;
    padding: 14px 20px;
    min-width: 120px;
    text-align: center;
}
.metric-val {
    font-size: 1.8rem;
    font-weight: 600;
    color: #63b3ed;
}
.metric-label {
    font-size: 0.75rem;
    color: #7fa8c9;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Remarks badge */
.remark-badge {
    display: inline-block;
    background: rgba(16,185,129,0.15);
    border: 1px solid rgba(16,185,129,0.3);
    color: #6ee7b7;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 0.82rem;
    margin-top: 8px;
    line-height: 1.5;
}
.remark-badge.warning {
    background: rgba(251,191,36,0.12);
    border-color: rgba(251,191,36,0.3);
    color: #fcd34d;
}
.remark-badge.danger {
    background: rgba(239,68,68,0.12);
    border-color: rgba(239,68,68,0.3);
    color: #fca5a5;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #1a56a0, #1e6eb5);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 500;
    padding: 0.45rem 1.2rem;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #1e6eb5, #2481d4);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(30,110,181,0.4);
}

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stDateInput > div > div > input {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(99,179,237,0.25) !important;
    border-radius: 8px !important;
    color: #e8edf5 !important;
}

/* Section header */
.section-head {
    font-family: 'DM Serif Display', serif;
    font-size: 1.3rem;
    color: #63b3ed;
    border-bottom: 1px solid rgba(99,179,237,0.2);
    padding-bottom: 8px;
    margin-bottom: 20px;
}

/* Divider */
hr { border-color: rgba(99,179,237,0.1) !important; }

/* Success / error messages */
.stSuccess { background: rgba(16,185,129,0.1) !important; border-color: rgba(16,185,129,0.3) !important; }
.stError   { background: rgba(239,68,68,0.1)  !important; border-color: rgba(239,68,68,0.3)  !important; }
</style>
""", unsafe_allow_html=True)

# ── Database ───────────────────────────────────────────────────────────────────
DB_PATH = "mira_patients.db"


def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT    NOT NULL,
            dob       TEXT    NOT NULL,
            email     TEXT    NOT NULL,
            glucose   REAL    NOT NULL,
            haemoglobin REAL  NOT NULL,
            cholesterol REAL  NOT NULL,
            remarks   TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()


init_db()

# ── Helpers ────────────────────────────────────────────────────────────────────


def valid_email(email):
    return re.match(r"^[\w\.\+\-]+@[\w\-]+\.[a-z]{2,}$", email, re.I)


def get_ai_remark(name, dob, glucose, haemoglobin, cholesterol):
    api_key = st.session_state.get("gemini_api_key", "")
    if not api_key:
        return "⚠️ No API key provided — AI remark skipped."
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        age = (date.today() - datetime.strptime(dob,
               "%Y-%m-%d").date()).days // 365
        prompt = f"""
You are a medical AI assistant. Based on the following patient blood test results, provide a brief, 
plain-English health risk assessment in 2-3 sentences. Mention specific risks if values are out of range.
Do NOT provide a diagnosis. Be factual and concise.

Patient: {name}, Age: {age}
Glucose: {glucose} mg/dL (normal: 70–99)
Haemoglobin: {haemoglobin} g/dL (normal: men 13.5–17.5, women 12–15.5)
Cholesterol: {cholesterol} mg/dL (normal: <200)

Provide only the health assessment, no headings or labels.
"""
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"API Error: {str(e)}"


def remark_class(remark):
    remark_lower = remark.lower()
    if any(w in remark_lower for w in ["high risk", "danger", "critical", "severe", "abnormal"]):
        return "danger"
    if any(w in remark_lower for w in ["elevated", "borderline", "monitor", "caution", "slightly"]):
        return "warning"
    return ""


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔑 Gemini API Key")
    api_key_input = st.text_input(
        "Paste your Gemini API key",
        type="password",
        value=st.session_state.get("gemini_api_key", ""),
        help="Get a free key at https://aistudio.google.com/app/apikey"
    )
    if api_key_input:
        st.session_state["gemini_api_key"] = api_key_input
        st.success("API key saved ✓")

    st.markdown("---")
    st.markdown("### 📋 Navigation")
    page = st.radio("", ["📊 Dashboard", "➕ Add Patient",
                    "✏️ Edit / Delete"], label_visibility="collapsed")
    st.markdown("---")
    st.caption(
        "MIRA – Medical Intelligence Robotic Automation\nBuilt with Python + Streamlit + Gemini AI")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="mira-header">
    <div>
        <div style="font-size:2.8rem">🏥</div>
    </div>
    <div>
        <p class="mira-title">MIRA</p>
        <p class="mira-subtitle">Medical Intelligence Robotic Automation · Patient Health Analytics</p>
    </div>
</div>
""", unsafe_allow_html=True)

# ── DASHBOARD ──────────────────────────────────────────────────────────────────
if page == "📊 Dashboard":
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM patients ORDER BY created_at DESC").fetchall()
    conn.close()

    cols = st.columns(3)
    cols[0].markdown(
        f'<div class="metric-box"><div class="metric-val">{len(rows)}</div><div class="metric-label">Total Patients</div></div>', unsafe_allow_html=True)

    flagged = sum(1 for r in rows if r[7] and any(w in r[7].lower() for w in [
                  "high risk", "elevated", "abnormal", "danger", "caution"]))
    cols[1].markdown(
        f'<div class="metric-box"><div class="metric-val" style="color:#fcd34d">{flagged}</div><div class="metric-label">Flagged</div></div>', unsafe_allow_html=True)

    today_count = sum(
        1 for r in rows if r[8] and r[8][:10] == str(date.today()))
    cols[2].markdown(
        f'<div class="metric-box"><div class="metric-val" style="color:#6ee7b7">{today_count}</div><div class="metric-label">Added Today</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-head">Patient Records</div>',
                unsafe_allow_html=True)

    search = st.text_input("🔍 Search by name or email",
                           placeholder="Type to filter...")

    if not rows:
        st.info("No patient records yet. Use **Add Patient** to get started.")
    else:
        filtered = [r for r in rows if search.lower() in r[1].lower(
        ) or search.lower() in r[3].lower()] if search else rows
        for r in filtered:
            pid, name, dob, email, glucose, haemo, chol, remarks, created = r
            rc = remark_class(remarks or "")
            with st.expander(f"👤  {name}   ·   {email}   ·   Added {created[:10]}"):
                c1, c2, c3 = st.columns(3)
                c1.metric("Glucose (mg/dL)", glucose)
                c2.metric("Haemoglobin (g/dL)", haemo)
                c3.metric("Cholesterol (mg/dL)", chol)
                st.caption(f"DOB: {dob}  |  ID: #{pid}")
                if remarks:
                    st.markdown(
                        f'<div class="remark-badge {rc}">🤖 {remarks}</div>', unsafe_allow_html=True)
                else:
                    st.caption("No AI remark generated yet.")

# ── ADD PATIENT ────────────────────────────────────────────────────────────────
elif page == "➕ Add Patient":
    st.markdown('<div class="section-head">Add New Patient</div>',
                unsafe_allow_html=True)

    with st.form("add_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        full_name = c1.text_input(
            "Full Name *", placeholder="e.g. Hajira Kulsum")
        email = c2.text_input(
            "Email Address *", placeholder="e.g. patient@email.com")
        dob = st.date_input("Date of Birth *",
                            min_value=date(1900, 1, 1), max_value=date.today())

        st.markdown("##### Blood Test Values")
        b1, b2, b3 = st.columns(3)
        glucose = b1.number_input(
            "Glucose (mg/dL) *", min_value=0.0, max_value=1000.0, step=0.1)
        haemoglobin = b2.number_input(
            "Haemoglobin (g/dL) *", min_value=0.0, max_value=30.0, step=0.1)
        cholesterol = b3.number_input(
            "Cholesterol (mg/dL) *", min_value=0.0, max_value=1000.0, step=0.1)

        submitted = st.form_submit_button(
            "💾 Save & Generate AI Remark", use_container_width=True)

    if submitted:
        errors = []
        if not full_name.strip():
            errors.append("Full name is required.")
        if not valid_email(email):
            errors.append("Invalid email address format.")
        if glucose <= 0:
            errors.append("Glucose must be a positive number.")
        if haemoglobin <= 0:
            errors.append("Haemoglobin must be a positive number.")
        if cholesterol <= 0:
            errors.append("Cholesterol must be a positive number.")

        if errors:
            for e in errors:
                st.error(e)
        else:
            # ── Duplicate check ────────────────────────────────────────────────
            conn = get_conn()
            duplicate = conn.execute(
                "SELECT id FROM patients WHERE LOWER(full_name)=? AND dob=? AND LOWER(email)=?",
                (full_name.strip().lower(), str(dob), email.strip().lower())
            ).fetchone()
            conn.close()

            if duplicate:
                st.error("⚠️ Duplicate record detected: A patient with the same name, date of birth, and email already exists in the database. This record has not been saved.")
            else:
                with st.spinner("🤖 Calling Gemini AI for health prediction..."):
                    remark = get_ai_remark(full_name, str(
                        dob), glucose, haemoglobin, cholesterol)
                conn = get_conn()
                conn.execute(
                    "INSERT INTO patients (full_name, dob, email, glucose, haemoglobin, cholesterol, remarks) VALUES (?,?,?,?,?,?,?)",
                    (full_name.strip(), str(dob), email.strip().lower(),
                     glucose, haemoglobin, cholesterol, remark)
                )
                conn.commit()
                conn.close()
                st.success(f"✅ Patient **{full_name}** added successfully!")
                rc = remark_class(remark)
                st.markdown(
                    f'<div class="remark-badge {rc}">🤖 AI Remark: {remark}</div>', unsafe_allow_html=True)

# ── EDIT / DELETE ──────────────────────────────────────────────────────────────
elif page == "✏️ Edit / Delete":
    st.markdown('<div class="section-head">Edit or Delete Patient</div>',
                unsafe_allow_html=True)

    conn = get_conn()
    rows = conn.execute(
        "SELECT id, full_name, email FROM patients ORDER BY full_name").fetchall()
    conn.close()

    if not rows:
        st.info("No patients in the database yet.")
    else:
        options = {f"#{r[0]} – {r[1]} ({r[2]})": r[0] for r in rows}
        selected_label = st.selectbox("Select Patient", list(options.keys()))
        selected_id = options[selected_label]

        conn = get_conn()
        p = conn.execute("SELECT * FROM patients WHERE id=?",
                         (selected_id,)).fetchone()
        conn.close()

        if p:
            pid, name, dob, email, glucose, haemo, chol, remarks, created = p

            tab1, tab2 = st.tabs(["✏️ Edit", "🗑️ Delete"])

            with tab1:
                with st.form("edit_form"):
                    c1, c2 = st.columns(2)
                    new_name = c1.text_input("Full Name", value=name)
                    new_email = c2.text_input("Email", value=email)
                    new_dob = st.date_input("Date of Birth", value=datetime.strptime(
                        dob, "%Y-%m-%d").date(), max_value=date.today())

                    b1, b2, b3 = st.columns(3)
                    new_glucose = b1.number_input(
                        "Glucose (mg/dL)", value=float(glucose), step=0.1)
                    new_haemo = b2.number_input(
                        "Haemoglobin (g/dL)", value=float(haemo), step=0.1)
                    new_chol = b3.number_input(
                        "Cholesterol (mg/dL)", value=float(chol), step=0.1)

                    regenerate = st.checkbox(
                        "🔄 Re-generate AI Remark", value=False)
                    save = st.form_submit_button(
                        "💾 Update Patient", use_container_width=True)

                if save:
                    errors = []
                    if not new_name.strip():
                        errors.append("Name is required.")
                    if not valid_email(new_email):
                        errors.append("Invalid email.")
                    if errors:
                        for e in errors:
                            st.error(e)
                    else:
                        new_remark = remarks
                        if regenerate:
                            with st.spinner("🤖 Regenerating AI remark..."):
                                new_remark = get_ai_remark(new_name, str(
                                    new_dob), new_glucose, new_haemo, new_chol)
                        conn = get_conn()
                        conn.execute(
                            "UPDATE patients SET full_name=?, dob=?, email=?, glucose=?, haemoglobin=?, cholesterol=?, remarks=? WHERE id=?",
                            (new_name.strip(), str(new_dob), new_email.strip().lower(
                            ), new_glucose, new_haemo, new_chol, new_remark, pid)
                        )
                        conn.commit()
                        conn.close()
                        st.success("✅ Patient record updated!")
                        if regenerate:
                            rc = remark_class(new_remark)
                            st.markdown(
                                f'<div class="remark-badge {rc}">🤖 {new_remark}</div>', unsafe_allow_html=True)

            with tab2:
                st.warning(
                    f"⚠️ You are about to permanently delete **{name}**'s record. This cannot be undone.")
                confirm = st.text_input(
                    "Type the patient's full name to confirm deletion:")
                if st.button("🗑️ Confirm Delete", type="primary"):
                    if confirm.strip().lower() == name.strip().lower():
                        conn = get_conn()
                        conn.execute("DELETE FROM patients WHERE id=?", (pid,))
                        conn.commit()
                        conn.close()
                        st.success(
                            f"✅ Patient **{name}** deleted successfully.")
                        st.rerun()
                    else:
                        st.error("Name doesn't match. Deletion cancelled.")
