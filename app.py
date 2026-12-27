

import os
import json
import hashlib
import secrets
import hmac
import re

import psycopg
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import tensorflow as tf

from PIL import Image
from datetime import datetime


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="EcoPulse | Smart Waste Intelligence",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# 2. DATABASE CONNECTION
# =========================================================

def connect_db():
    return psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "ecopulse"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
        connect_timeout=10
    )


# =========================================================
# 3. DATABASE CONNECTION CHECK
# =========================================================

def check_database_connection():

    try:
        with connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()

        return True

    except psycopg.OperationalError as e:
        st.error("PostgreSQL connection failed.")
        st.error("Check that PostgreSQL is running and your connection settings are correct.")
        st.code(str(e))
        return False

    except psycopg.Error as e:
        st.error("PostgreSQL reported a database error.")
        st.code(str(e))
        return False


# =========================================================
# 4. CREATE DATABASE TABLES
# =========================================================

def create_users_table():

    with connect_db() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)


def create_database():

    with connect_db() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS waste_records (
                    id BIGSERIAL PRIMARY KEY,
                    category VARCHAR(50) NOT NULL,
                    confidence DOUBLE PRECISION NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    user_id INTEGER REFERENCES users(id)
                )
            """)

            cur.execute("""
                ALTER TABLE waste_records
                ADD COLUMN IF NOT EXISTS user_id INTEGER
                REFERENCES users(id)
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_waste_records_user
                ON waste_records(user_id)
            """)


# =========================================================
# 5. PASSWORD HASHING
# =========================================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return password_hash, salt


# =========================================================
# 6. REGISTER USER
# =========================================================

def register_user(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not password:
        return False, "Please fill in all fields."

    if len(username) < 3 or len(username) > 50:
        return False, "Username must contain 3–50 characters."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    password_hash, salt = hash_password(password)

    try:

        with connect_db() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    INSERT INTO users
                    (username, email, password_hash, password_salt)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT DO NOTHING
                    RETURNING id
                """, (
                    username,
                    email,
                    password_hash,
                    salt
                ))

                result = cur.fetchone()

        if result:
            return True, "Account created successfully!"

        return False, "Username or email already exists."

    except psycopg.Error as e:
        return False, f"Registration error: {e}"


# =========================================================
# 7. LOGIN USER
# =========================================================

def login_user(username, password):

    try:

        with connect_db() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT id, username, password_hash, password_salt
                    FROM users
                    WHERE LOWER(username) = LOWER(%s)
                """, (username.strip(),))

                user = cur.fetchone()

        if not user:
            return None

        user_id, db_username, stored_hash, salt = user

        calculated_hash, _ = hash_password(password, salt)

        if hmac.compare_digest(calculated_hash, stored_hash):

            return {
                "id": user_id,
                "username": db_username
            }

        return None

    except psycopg.Error as e:
        st.error(f"Login database error: {e}")
        return None


# =========================================================
# 8. LOGIN AND REGISTRATION UI
# =========================================================

def show_auth_page():

    st.markdown("""
    <div style="text-align:center;padding:25px;">
        <h1 style="color:#22c55e;">♻️ EcoPulse</h1>
        <h3>Smart Waste Intelligence System</h3>
        <p>AI-powered waste classification for a greener future.</p>
    </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "📝 Create Account"]
        )

        with login_tab:

            st.subheader("Welcome Back")

            with st.form("login_form"):

                username = st.text_input("Username")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if submitted:

                    if not username or not password:
                        st.warning("Enter your username and password.")

                    else:

                        user = login_user(username, password)

                        if user:
                            st.session_state["user"] = user
                            st.rerun()

                        else:
                            st.error("Invalid username or password.")

        with register_tab:

            st.subheader("Create Your Account")

            with st.form("register_form"):

                new_username = st.text_input("Choose Username")
                new_email = st.text_input("Email Address")

                new_password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Register",
                    use_container_width=True
                )

                if submitted:

                    if new_password != confirm_password:
                        st.error("Passwords do not match.")

                    else:

                        success, message = register_user(
                            new_username,
                            new_email,
                            new_password
                        )

                        if success:
                            st.success(message)
                            st.info("Please login now.")

                        else:
                            st.error(message)


# =========================================================
# 9. LOGIN PROTECTION
# =========================================================

def require_login():

    if "user" not in st.session_state:

        show_auth_page()
        st.stop()

    with st.sidebar:

        st.success(
            f"Logged in as {st.session_state['user']['username']}"
        )

        if st.button("Logout", use_container_width=True):

            del st.session_state["user"]
            st.rerun()


# =========================================================
# 10. SAVE PREDICTION
# =========================================================

def save_record(category, confidence):

    user_id = st.session_state["user"]["id"]

    with connect_db() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO waste_records
                (category, confidence, created_at, user_id)
                VALUES (%s, %s, %s, %s)
            """, (
                category,
                float(confidence),
                datetime.now(),
                user_id
            ))


# =========================================================
# 11. GET USER PREDICTIONS
# =========================================================

def get_records():

    user_id = st.session_state["user"]["id"]

    with connect_db() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT id, category, confidence, created_at
                FROM waste_records
                WHERE user_id = %s
                ORDER BY id DESC
            """, (user_id,))

            rows = cur.fetchall()

            columns = [
                desc.name for desc in cur.description
            ]

    return pd.DataFrame(rows, columns=columns)


# =========================================================
# 12. DATABASE INITIALIZATION
# =========================================================

if not check_database_connection():
    st.warning(
        "EcoPulse cannot continue until the PostgreSQL connection is fixed."
    )
    st.stop()

try:
    create_users_table()
    create_database()

except psycopg.Error as e:
    st.error("Could not initialize the database tables.")
    st.code(str(e))
    st.stop()


# =========================================================
# 13. LOGIN REQUIRED
# =========================================================

require_login()


# =========================================================
# 14. DASHBOARD THEME
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
      radial-gradient(circle at 80% 0%, rgba(34,197,94,.10), transparent 28%),
      linear-gradient(135deg, #0b1220, #101a2b 55%, #0b1220);
    color: #f4f7fb;
}

[data-testid="stHeader"] {
    background: rgba(11,18,32,.88);
}

.block-container {
    padding-top: 1.6rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

h1, h2, h3, h4, p, label {
    color: #f4f7fb;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111b2b, #0d1625);
    border-right: 1px solid rgba(255,255,255,.07);
}

section[data-testid="stSidebar"] * {
    color: #eaf0f8;
}

.sidebar-brand {
    background: linear-gradient(135deg, #22c55e, #4ade80);
    color: white;
    padding: 14px;
    border-radius: 16px;
    font-size: 21px;
    font-weight: 800;
}

.panel, .metric-card, .mini-card {
    background: linear-gradient(145deg, #202e43, #172337);
    border: 1px solid rgba(255,255,255,.08);
    border-radius: 17px;
    padding: 20px;
    margin-bottom: 12px;
}

.metric-value {
    color: white;
    font-size: 29px;
    font-weight: 800;
    margin-top: 8px;
}

.metric-label {
    color: #9eacc0;
    font-size: 12px;
    font-weight: 600;
}

.metric-note {
    color: #86efac;
    font-size: 12px;
}

.hero {
    background: linear-gradient(110deg, rgba(34,197,94,.20), #172337);
    border: 1px solid rgba(74,222,128,.20);
    border-radius: 22px;
    padding: 30px;
    margin-bottom: 22px;
}

.eyebrow {
    color: #86efac;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.section-title {
    font-size: 18px;
    font-weight: 750;
    margin: 22px 0 12px;
}

.stButton > button, .stDownloadButton > button {
    background: linear-gradient(135deg, #22c55e, #4ade80);
    color: white;
    border: 0;
    border-radius: 11px;
    font-weight: 700;
}

.stButton > button:hover {
    background: #16a34a;
    color: white;
}

div[data-testid="stFileUploader"] {
    background: #172337;
    border: 1px dashed rgba(74,222,128,.55);
    border-radius: 16px;
    padding: 13px;
}

div[data-baseweb="select"] > div,
.stTextInput input {
    background: #1b293d;
    color: white;
}

[data-testid="stMetric"] {
    background: #1b293d;
    border: 1px solid rgba(255,255,255,.08);
    padding: 15px;
    border-radius: 15px;
}

hr {
    border-color: rgba(255,255,255,.09);
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 15. AI MODEL
# =========================================================

@st.cache_resource
def load_model():
    model = tf.keras.models.load_model("models/waste_model.keras")

    with open("models/classes.json", "r") as f:
        classes = json.load(f)

    return model, classes

# =========================================================
# 16. WASTE INFORMATION
# =========================================================

waste_info = {

    "cardboard": {
        "bin": "Dry Waste",
        "tip": "Keep cardboard clean and dry. Flatten boxes before recycling.",
        "emoji": "📦"
    },

    "glass": {
        "bin": "Glass Recycling",
        "tip": "Separate glass carefully and use an authorized collection point.",
        "emoji": "🍾"
    },

    "metal": {
        "bin": "Dry Recyclable Waste",
        "tip": "Empty and clean metal containers before recycling.",
        "emoji": "🥫"
    },

    "paper": {
        "bin": "Dry Waste",
        "tip": "Keep paper clean and dry.",
        "emoji": "📄"
    },

    "plastic": {
        "bin": "Dry Recyclable Waste",
        "tip": "Empty and clean plastic containers before recycling.",
        "emoji": "🧴"
    },

    "trash": {
        "bin": "Residual Waste",
        "tip": "Check local waste disposal guidelines.",
        "emoji": "🗑️"
    }
}


# =========================================================
# 17. CHART SETTINGS
# =========================================================

CHART_COLORS = [
    "#22c55e", "#4ade80", "#86efac",
    "#16a34a", "#34d399", "#a3e635"
]


def style_chart(fig, height=310):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dce5f0", size=11),
        margin=dict(l=12, r=12, t=48, b=12),
        height=height
    )

    return fig


# =========================================================
# 18. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">♻️ EcoPulse</div>',
        unsafe_allow_html=True
    )

    st.caption("SMART WASTE INTELLIGENCE SYSTEM")

    nav_options = [
        "🏠  Overview",
        "📷  Waste Detection",
        "📊  Analytics",
        "🕘  History",
        "🌿  About"
    ]

    requested_page = st.session_state.pop(
        "nav_target", "🏠  Overview"
    )

    default_index = (
        nav_options.index(requested_page)
        if requested_page in nav_options else 0
    )

    page = st.radio(
        "WORKSPACE",
        nav_options,
        index=default_index
    )

    st.divider()
    st.markdown("**SYSTEM STATUS**")
    st.success("AI model interface ready")
    st.caption("TensorFlow · PostgreSQL · Streamlit")


# =========================================================
# 19. OVERVIEW
# =========================================================

if page == "🏠  Overview":

    df = get_records()

    total = len(df)

    recyclable = int(
        df["category"].isin([
            "cardboard", "glass", "metal", "paper", "plastic"
        ]).sum()
    ) if total else 0

    avg_conf = float(df["confidence"].mean()) if total else 0

    recycle_rate = recyclable / total * 100 if total else 0

    st.markdown("""
    <div class="hero">
        <div class="eyebrow">SMART WASTE INTELLIGENCE</div>
        <h1>Waste smarter. Live greener.</h1>
        <p>Welcome to EcoPulse — your AI-powered waste classification assistant.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Your waste overview")

    m1, m2, m3, m4 = st.columns(4)

    metrics = [
        (m1, "TOTAL CLASSIFIED", f"{total:,}", "Your analyzed images"),
        (m2, "RECYCLABLE ITEMS", f"{recyclable:,}", f"{recycle_rate:.1f}% of records"),
        (m3, "AVG. AI CONFIDENCE", f"{avg_conf:.1f}%" if total else "—", "Average confidence"),
        (m4, "WASTE CATEGORIES", "06", "Supported categories")
    ]

    for col, label, value, note in metrics:

        with col:

            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                    <div class="metric-note">{note}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    if st.button("📷 Open Waste Detection", use_container_width=True):

        st.session_state["nav_target"] = "📷  Waste Detection"
        st.rerun()

    st.markdown("### Your recent activity")

    if df.empty:

        st.info("No scans yet. Upload a waste image to get started.")

    else:

        for _, row in df.head(5).iterrows():

            category = str(row["category"]).lower()

            emoji = waste_info.get(category, {}).get("emoji", "♻️")

            st.markdown(
                f"""
                <div class="mini-card">
                    {emoji} <b>{category.title()}</b>
                    <span style="float:right;color:#86efac;">
                        {row['confidence']:.1f}%
                    </span>
                    <br>
                    <small>{row['created_at']}</small>
                </div>
                """,
                unsafe_allow_html=True
            )


# =========================================================
# 20. WASTE DETECTION
# =========================================================

elif page == "📷  Waste Detection":

    st.markdown(
        '<div class="eyebrow">COMPUTER VISION</div>',
        unsafe_allow_html=True
    )

    st.title("AI Waste Detection")
    st.caption("Upload a JPG, JPEG, or PNG image.")

    upload_col, preview_col = st.columns(2)

    with upload_col:

        uploaded_file = st.file_uploader(
            "Choose a waste image",
            type=["jpg", "jpeg", "png"]
        )

        st.markdown("""
        <div class="panel">
            <b>SUPPORTED CLASSES</b>
            <p>📦 Cardboard · 🍾 Glass · 🥫 Metal</p>
            <p>📄 Paper · 🧴 Plastic · 🗑️ Trash</p>
        </div>
        """, unsafe_allow_html=True)

    if uploaded_file:

        try:

            image = Image.open(uploaded_file).convert("RGB")

            with preview_col:
                st.subheader("Image Preview")
                st.image(image, use_container_width=True)

            if st.button(
                "✨ Analyze Waste",
                type="primary",
                use_container_width=True
            ):

                with st.spinner("Analyzing your image..."):

                    model, classes = load_model()

                    resized = image.resize((224, 224))

                    arr = np.asarray(
                        resized,
                        dtype=np.float32
                    )

                    arr = np.expand_dims(arr, axis=0)

                    predictions = model.predict(
                        arr,
                        verbose=0
                    )[0]

                index = int(np.argmax(predictions))
                category = str(classes[index]).lower()
                confidence = float(predictions[index]) * 100

                # Check predicted category
                if category not in waste_info:

                    st.warning("Unsupported prediction category.")

                else:

                    info = waste_info[category]

                    # Save prediction
                    save_record(category, confidence)

                    st.success("Prediction saved successfully!")

                    # Display prediction and disposal advice
                    result_col, advice_col = st.columns(2)

                    with result_col:

                        st.markdown(
                            f"""
                            <div class="metric-card">
                                <div class="metric-label">
                                    PREDICTED CATEGORY
                                </div>
                                <div class="metric-value">
                                    {info['emoji']} {category.title()}
                                </div>
                                <div class="metric-note">
                                    AI Confidence: {confidence:.2f}%
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                        st.progress(min(confidence / 100, 1.0))

                    with advice_col:

                        st.markdown(
                            f"""
                            <div class="panel">
                                <div class="eyebrow">
                                    RECOMMENDED DISPOSAL
                                </div>
                                <h3>{info['bin']}</h3>
                                <p>{info['tip']}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                    # Confidence chart
                    st.subheader("📊 AI Prediction Confidence")

                    result_df = pd.DataFrame({
                        "Category": classes,
                        "Confidence": np.asarray(predictions) * 100
                    }).sort_values(
                        "Confidence",
                        ascending=True
                    )

                    fig = px.bar(
                        result_df,
                        x="Confidence",
                        y="Category",
                        orientation="h",
                        text="Confidence",
                        color="Confidence",
                        color_continuous_scale=[
                            "#52647f",
                            "#22c55e"
                        ],
                        range_x=[0, 100],
                        title="Confidence Level for Each Waste Category"
                    )

                    fig.update_traces(
                        texttemplate="%{text:.1f}%",
                        textposition="outside"
                    )

                    fig.update_layout(
                        xaxis_title="Confidence (%)",
                        yaxis_title="Waste Category",
                        showlegend=False
                    )

                    st.plotly_chart(
                        style_chart(fig, 350),
                        use_container_width=True
                    )

                    # Low confidence warning below chart
                    if confidence < 55:

                        st.info(
                            "The AI prediction has low confidence. "
                            "Please verify the result before disposing "
                            "of the item."
                        )

        except Exception as error:

            st.error(f"Prediction error: {error}")

    else:

        with preview_col:
            st.info("Your image preview will appear here.")
        

# =========================================================
# 21. ANALYTICS
# =========================================================

elif page == "📊  Analytics":

    st.markdown('<div class="eyebrow">DATA INSIGHTS</div>',
                unsafe_allow_html=True)

    st.title("Your Waste Analytics")

    df = get_records()

    if df.empty:

        st.info("No records yet. Analyze an image to start.")

    else:

        total = len(df)
        avg_conf = df["confidence"].mean()
        unique = df["category"].nunique()

        recyclable = int(
            df["category"].isin([
                "cardboard", "glass", "metal", "paper", "plastic"
            ]).sum()
        )

        k1, k2, k3, k4 = st.columns(4)

        k1.metric("Total Scans", total)
        k2.metric("Average Confidence", f"{avg_conf:.1f}%")
        k3.metric("Categories Found", f"{unique}/6")
        k4.metric("Recyclable Items", recyclable)

        counts = (
            df["category"]
            .value_counts()
            .rename_axis("Category")
            .reset_index(name="Count")
        )

        pie_col, bar_col = st.columns(2)

        with pie_col:

            fig = px.pie(
                counts,
                names="Category",
                values="Count",
                hole=0.62,
                title="Your Waste Composition",
                color_discrete_sequence=CHART_COLORS
            )

            st.plotly_chart(
                style_chart(fig, 350),
                use_container_width=True
            )

        with bar_col:

            fig = px.bar(
                counts,
                x="Count",
                y="Category",
                orientation="h",
                title="Category Comparison",
                color="Count",
                color_continuous_scale=["#52647f", "#22c55e"]
            )

            st.plotly_chart(
                style_chart(fig, 350),
                use_container_width=True
            )

        df["created_at"] = pd.to_datetime(
            df["created_at"],
            errors="coerce"
        )

        daily = (
            df.dropna(subset=["created_at"])
            .groupby(df["created_at"].dt.date)
            .size()
            .reset_index(name="Items")
        )

        daily.columns = ["Date", "Items"]

        if not daily.empty:

            fig = px.line(
                daily,
                x="Date",
                y="Items",
                markers=True,
                title="Your Daily Classification Activity"
            )

            fig.update_traces(
                line_color="#22c55e",
                line_width=3
            )

            st.plotly_chart(
                style_chart(fig, 330),
                use_container_width=True
            )


# =========================================================
# 22. HISTORY
# =========================================================

elif page == "🕘  History":

    st.markdown('<div class="eyebrow">YOUR ACTIVITY</div>',
                unsafe_allow_html=True)

    st.title("Your Classification History")

    st.caption("Only your own saved predictions are displayed here.")

    df = get_records()

    if df.empty:

        st.info("No history available yet.")

    else:

        st.metric("Your Saved Classifications", len(df))

        display_df = df.copy()

        display_df["category"] = (
            display_df["category"].str.title()
        )

        display_df["confidence"] = display_df[
            "confidence"
        ].map(lambda value: f"{value:.2f}%")

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download My CSV Report",
            data=csv_data,
            file_name="my_ecopulse_report.csv",
            mime="text/csv"
        )


# =========================================================
# 23. ABOUT
# =========================================================

elif page == "🌿  About":

    st.markdown('<div class="eyebrow">THE PROJECT</div>',
                unsafe_allow_html=True)

    st.title("About EcoPulse")

    st.markdown("""
    <div class="hero">
        <h1>Technology for a cleaner tomorrow.</h1>
        <p>
        EcoPulse is an AI-powered waste classification and analytics
        application designed to support responsible waste segregation
        and environmental awareness.
        </p>
    </div>
    """, unsafe_allow_html=True)

    x, y = st.columns(2)

    with x:

        st.markdown("""
        <div class="panel">
            <h3>Project Objectives</h3>
            <p>♻️ Identify six common waste categories.</p>
            <p>🤖 Use an AI image classification model.</p>
            <p>🧭 Recommend responsible disposal guidance.</p>
            <p>📊 Track personal classification activity.</p>
            <p>🔐 Provide individual user accounts.</p>
        </div>
        """, unsafe_allow_html=True)

    with y:

        st.markdown("""
        <div class="panel">
            <h3>Technology Stack</h3>
            <p>Python · TensorFlow · MobileNetV2</p>
            <p>Streamlit · PostgreSQL · Psycopg</p>
            <p>NumPy · Pandas · Pillow</p>
            <p>Plotly · Python hashlib</p>
        </div>
        """, unsafe_allow_html=True)
