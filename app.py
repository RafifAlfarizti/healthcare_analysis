import sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Enterprise Healthcare Clinical Risk Engine",
    page_icon="🏥",
    layout="wide",
)

# ==========================================
# 🔒 DAFTAR EMAIL YANG DIIZINKAN (FALLBACK JIKA SECRETS KOSONG)
# ==========================================
DEFAULT_ALLOWED_EMAILS = {
    "rafifalfarizti@gmail.com","pembeli1@gmail.com"
    # Tambah email pembeli lain di sini, huruf kecil semua
}


def get_allowed_emails() -> set[str]:
    allowed = {e.strip().lower() for e in DEFAULT_ALLOWED_EMAILS if e.strip()}
    try:
        secret_emails = st.secrets.get("ALLOWED_EMAILS", [])
        if isinstance(secret_emails, str):
            secret_emails = [x.strip() for x in secret_emails.split(",")]
        for email in secret_emails:
            if str(email).strip():
                allowed.add(str(email).strip().lower())
    except Exception:
        pass
    return allowed


def log_login_attempt(email: str, status: str) -> None:
    try:
        log_conn = sqlite3.connect("security_logs.db")
        log_cursor = log_conn.cursor()
        log_cursor.execute(
            "CREATE TABLE IF NOT EXISTS login_attempts ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, "
            "email TEXT, "
            "status TEXT)"
        )
        log_cursor.execute(
            "INSERT INTO login_attempts (email, status) VALUES (?, ?)",
            (email, status),
        )
        log_conn.commit()
        log_conn.close()
    except Exception:
        pass


# ==========================================
# 🔒 SECURITY ENGINE: ALLOWLIST-BASED GATE
# ==========================================
def check_auth():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
        st.session_state["buyer_email"] = ""

    if not st.session_state["authenticated"]:
        allowed_emails = get_allowed_emails()

        st.markdown("### 🏥 Enterprise CDSS & Risk Engine Security Gate")
        st.info(
            "Aplikasi ini dilindungi hak cipta intelektual. "
            "Silakan masukkan email terdaftar Anda untuk verifikasi lisensi."
        )

        with st.expander("Lihat status allowlist aktif"):
            st.write(f"Jumlah email terdaftar: **{len(allowed_emails)}**")
            if not allowed_emails:
                st.warning("Belum ada email di `ALLOWED_EMAILS` maupun `DEFAULT_ALLOWED_EMAILS`.")

        email_input = st.text_input(
            "Masukkan Email Lisensi Pembeli:",
            placeholder="contoh: pembeli@gmail.com",
        )
        if st.button("Verifikasi Lisensi & Masuk Aplikasi"):
            clean_email = email_input.strip().lower()

            if clean_email and clean_email in allowed_emails:
                log_login_attempt(clean_email, "SUKSES_LOGIN")
                st.session_state["authenticated"] = True
                st.session_state["buyer_email"] = clean_email
                st.success(f"✅ Lisensi Aktif! Selamat Datang, {clean_email}.")
                st.rerun()
            else:
                log_login_attempt(clean_email, "GAGAL_LISENSI_TIDAK_VALID")
                st.error(
                    "❌ Lisensi tidak valid atau email Anda belum terdaftar. "
                    "Silakan hubungi developer."
                )
        st.stop()


# Jalankan gerbang keamanan
check_auth()

# ==========================================
# 📂 MULTI-TENANT STORAGE ENGINE (Isolasi Data Per-Pembeli)
# ==========================================
safe_email = (
    st.session_state["buyer_email"]
    .replace("@", "_")
    .replace(".", "_")
)
buyer_db_name = f"db_tenant_{safe_email}.db"
conn = sqlite3.connect(buyer_db_name)

# Sidebar untuk Parameter Medis
st.sidebar.header(f"👤 Pengguna: {st.session_state['buyer_email']}")
if st.sidebar.button("Keluar / Logout 🔓"):
    st.session_state["authenticated"] = False
    st.session_state["buyer_email"] = ""
    conn.close()
    st.rerun()

st.sidebar.write("---")
st.sidebar.header("🩺 Parameter & Ambang Batas Medis")
hba1c_threshold = st.sidebar.number_input("HbA1c Threshold", value=6.5, step=0.1)
sbp_threshold = st.sidebar.number_input("Systolic BP Threshold", value=130, step=5)
bmi_threshold = st.sidebar.number_input("BMI Obesity Threshold", value=30.0, step=0.5)

st.sidebar.header("⚖️ Bobot Risk Scoring")
w_smoker = st.sidebar.slider("Bobot Perokok", 0.0, 1.0, 0.35, 0.05)
w_hba1c = st.sidebar.slider("Bobot HbA1c", 0.0, 1.0, 0.25, 0.05)
w_sbp = st.sidebar.slider("Bobot Hipertensi", 0.0, 1.0, 0.20, 0.05)
w_bmi = st.sidebar.slider("Bobot Obesitas", 0.0, 1.0, 0.10, 0.05)
w_chr = st.sidebar.slider("Bobot Komorbiditas (per unit)", 0.0, 1.0, 0.10, 0.05)

st.sidebar.header("🎯 Cutoff Kategori")
cut_mod = st.sidebar.number_input("Cutoff Moderate Risk", value=0.35, step=0.05)
cut_high = st.sidebar.number_input("Cutoff High Risk", value=0.65, step=0.05)

st.title("🏥 Enterprise Healthcare Clinical Risk Engine & CDSS")
st.markdown(
    f"**Platform Decision Support System & Risk Analytics Terintegrasi** | "
    f"Database: `{buyer_db_name}`"
)

# Simulasi Data Input Form atau File Upload
tab1, tab2 = st.tabs(["Single Patient Entry", "Upload Batch Data (CSV/Excel)"])

with tab1:
    st.subheader("Input Data Pasien Tunggal")
    col1, col2, col3 = st.columns(3)
    with col1:
        name = st.text_input("Nama Pasien", "Budi Santoso")
        age = st.number_input("Usia (Tahun)", min_value=1, max_value=120, value=45)
        gender = st.selectbox("Jenis Kelamin", ["Laki-laki", "Perempuan"])
    with col2:
        bmi = st.number_input("BMI (kg/m²)", value=28.5)
        hba1c = st.number_input("HbA1c (%)", value=7.2)
        smoker = st.selectbox("Perokok Aktif", ["Ya", "Tidak"])
    with col3:
        systolic = st.number_input("Sistolik BP (mmHg)", value=140)
        diastolic = st.number_input("Diastolik BP (mmHg)", value=90)
        chronic_count = st.number_input(
            "Jumlah Komorbiditas Kronis", min_value=0, max_value=10, value=1
        )

    if st.button("Analisis Risiko Pasien"):
        # MAP
        map_val = np.round(diastolic + (1 / 3) * (systolic - diastolic), 1)

        # Flags
        flag_smk = 1 if smoker == "Ya" else 0
        flag_h = 1 if hba1c >= hba1c_threshold else 0
        flag_bp = 1 if systolic >= sbp_threshold else 0
        flag_ob = 1 if bmi >= bmi_threshold else 0

        # Calculation
        crs = (
            (w_smoker * flag_smk)
            + (w_hba1c * flag_h)
            + (w_sbp * flag_bp)
            + (w_bmi * flag_ob)
            + (w_chr * chronic_count)
        )
        crs = np.round(np.clip(crs, 0.0, 1.0), 4)

        # Category
        if crs < cut_mod:
            category = "Low Risk"
            color = "green"
        elif crs < cut_high:
            category = "Moderate Risk"
            color = "orange"
        else:
            category = "High Risk / Severe"
            color = "red"

        # Actuarial Mortality
        base_qx = 0.0005 * np.exp(0.06 * age)
        m_smk = 1.75 if flag_smk == 1 else 1.0
        m_bmi = 1.35 if flag_ob == 1 else 1.0
        m_chr = 1.20**chronic_count
        adj_mort = np.round(np.clip(base_qx * m_smk * m_bmi * m_chr, 0.0, 0.99), 5)

        st.write("---")
        st.markdown(f"### Hasil Diagnosis & Analisis Risiko: **{name}**")

        res_col1, res_col2 = st.columns(2)
        with res_col1:
            st.metric("Composite Risk Score (CRS)", f"{crs}")
            st.markdown(
                f"Kategori Risiko: <span style='color:{color}; font-weight:bold; font-size:20px;'>{category}</span>",
                unsafe_allow_html=True,
            )
            st.write(f"**Mean Arterial Pressure (MAP):** {map_val} mmHg")
        with res_col2:
            st.metric("Adjusted Mortality Rate (qx)", f"{adj_mort:.5f}")
            st.write(f"*Base qx:* {base_qx:.5f}")

with tab2:
    st.subheader("Proses Data Pasien Secara Massal")
    st.info(
        "Gunakan fitur ini untuk memproses file Excel/CSV berisi ratusan rekam medis sekaligus. "
        "Data yang Anda unggah disimpan terisolasi khusus di profil database Anda."
    )
    uploaded_file = st.file_uploader("Unggah File CSV Pasien", type=["csv"])
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        st.write("Data Mentah:", df.head())
        df.to_sql("uploaded_data", conn, if_exists="append", index=False)
        st.success(
            f"✅ Berhasil mengimpor {len(df)} data ke database aman Anda `{buyer_db_name}`."
        )
