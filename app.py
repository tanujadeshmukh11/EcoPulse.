import os
import json
import psycopg
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import tensorflow as tf
from PIL import Image

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="EcoPulse | Smart Waste Intelligence",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# DARK DASHBOARD THEME
# =========================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #0b1220;
    --panel: #151f30;
    --panel-2: #1c293d;
    --panel-3: #222f45;
    --orange: #22c55e;
    --orange-light: #86efac;
    --text: #f4f7fb;
    --muted: #9aa8bb;
    --border: rgba(255,255,255,.07);
}
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp {
    background:
      radial-gradient(circle at 80% 0%, rgba(34,197,94,.10), transparent 28%),
      linear-gradient(135deg, #0b1220 0%, #101a2b 55%, #0b1220 100%);
    color: var(--text);
}
[data-testid="stHeader"] { background: rgba(11,18,32,.88); }
[data-testid="stToolbar"] { right: 1rem; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1500px; }
h1, h2, h3, h4, p, label { color: var(--text); }
h1 { font-weight: 800 !important; letter-spacing: -1.1px; }
h2, h3 { font-weight: 700 !important; letter-spacing: -.4px; }
small, .stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111b2b 0%, #0d1625 100%);
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] > div { padding-top: 1.4rem; }
section[data-testid="stSidebar"] * { color: #eaf0f8; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 10px 13px;
    border-radius: 11px;
    margin: 4px 0;
    transition: all .2s ease;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(34,197,94,.13);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(90deg, rgba(34,197,94,.25), rgba(34,197,94,.08));
    border: 1px solid rgba(34,197,94,.28);
}
.sidebar-brand {
    background: linear-gradient(135deg, #22c55e, #4ade80);
    color: #fff; padding: 14px 15px; border-radius: 16px;
    font-size: 20px; font-weight: 800; letter-spacing: -.5px;
    box-shadow: 0 8px 28px rgba(34,197,94,.2);
}
.sidebar-sub { color: #9aa8bb; font-size: 11px; margin: 10px 3px 22px; }

/* Dashboard cards */
.panel {
    background: linear-gradient(145deg, rgba(31,45,66,.98), rgba(20,31,48,.98));
    border: 1px solid var(--border);
    border-radius: 19px;
    padding: 21px 22px;
    box-shadow: 0 12px 30px rgba(0,0,0,.16);
}
.metric-card {
    background: linear-gradient(145deg, #202e43, #172337);
    border: 1px solid rgba(255,255,255,.07);
    border-radius: 17px; padding: 19px 20px; min-height: 128px;
    box-shadow: 0 10px 24px rgba(0,0,0,.13);
}
.metric-label { color: #9eacc0; font-size: 12px; font-weight: 600; }
.metric-value { color: #fff; font-size: 29px; font-weight: 800; margin-top: 9px; letter-spacing: -.8px; }
.metric-note { color: #86efac; font-size: 11px; margin-top: 4px; }
.eyebrow { color: #86efac; text-transform: uppercase; font-size: 10px; font-weight: 800; letter-spacing: 1.6px; }
.hero {
    background: linear-gradient(110deg, rgba(34,197,94,.20), rgba(34,197,94,.04) 48%, rgba(31,45,66,.85)),
                #172337;
    border: 1px solid rgba(74,222,128,.20);
    border-radius: 22px; padding: 30px 32px; margin-bottom: 22px;
    box-shadow: 0 16px 38px rgba(0,0,0,.18);
}
.hero h1 { margin: 7px 0 8px; font-size: 34px; }
.hero p { color: #bdc8d7; max-width: 720px; margin-bottom: 0; }
.section-title { font-size: 17px; font-weight: 750; margin: 22px 0 12px; color: #f4f7fb; }
.mini-card {
    background: #1b293d; border: 1px solid var(--border);
    border-radius: 16px; padding: 17px; min-height: 135px;
}
.mini-icon { font-size: 23px; margin-bottom: 9px; }
.mini-title { font-weight: 700; color: #f4f7fb; margin-bottom: 5px; }
.mini-copy { color: #9eacc0; font-size: 12px; line-height: 1.55; }

/* Inputs, buttons, uploader */
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(135deg, #22c55e, #4ade80) !important;
    color: white !important; border: 0 !important; border-radius: 11px !important;
    padding: .62rem 1.1rem !important; font-weight: 700 !important;
    box-shadow: 0 7px 18px rgba(255,112,67,.18);
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: #16a34a !important; border: 0 !important; transform: translateY(-1px);
}
div[data-testid="stFileUploader"] {
    background: #172337; border: 1px dashed rgba(74,222,128,.55);
    border-radius: 16px; padding: 13px;
}
div[data-testid="stFileUploader"] section { background: transparent; }
[data-testid="stMetric"] {
    background: #1b293d; border: 1px solid var(--border);
    padding: 15px 17px; border-radius: 15px;
}
[data-testid="stMetricLabel"] { color: #a9b5c6 !important; }
[data-testid="stMetricValue"] { color: #fff !important; }
[data-testid="stAlert"] { border-radius: 13px; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border-radius: 13px; overflow: hidden; }
hr { border-color: rgba(255,255,255,.09); }
div[data-baseweb="select"] > div, .stTextInput input {
    background: #1b293d; color: #fff; border-color: var(--border);
}
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# =========================================================
# POSTGRESQL DATABASE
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


def create_database():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS waste_records (
                    id BIGSERIAL PRIMARY KEY,
                    category VARCHAR(50) NOT NULL,
                    confidence DOUBLE PRECISION NOT NULL,
                    created_at TIMESTAMP NOT NULL
                )
            """)


def save_record(category, confidence):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO waste_records
                (category, confidence, created_at)
                VALUES (%s, %s, %s)
            """, (
                category,
                float(confidence),
                datetime.now()
            ))


def get_records():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, category, confidence, created_at
                FROM waste_records
                ORDER BY id DESC
            """)

            rows = cur.fetchall()
            columns = [desc.name for desc in cur.description]

    return pd.DataFrame(rows, columns=columns)


# Initialize PostgreSQL table
create_database()


# =========================================================
# AI MODEL
# =========================================================
@st.cache_resource
def load_model():
    model = tf.keras.models.load_model("models/waste_model.keras")
    with open("models/classes.json", "r", encoding="utf-8") as file:
        classes = json.load(file)
    return model, classes

# =========================================================
# WASTE GUIDANCE
# =========================================================
waste_info = {
    "cardboard": {
        "bin": "Dry Waste",
        "tip": "Keep cardboard clean and dry. Flatten boxes before placing them in the recycling stream.",
        "emoji": "📦",
    },
    "glass": {
        "bin": "Glass Recycling",
        "tip": "Separate glass carefully and use an authorized collection point. Do not mix broken glass loosely with other waste.",
        "emoji": "🍾",
    },
    "metal": {
        "bin": "Dry Recyclable Waste",
        "tip": "Empty and clean metal containers before recycling.",
        "emoji": "🥫",
    },
    "paper": {
        "bin": "Dry Waste",
        "tip": "Keep paper clean and dry. Avoid mixing it with food waste or liquids.",
        "emoji": "📄",
    },
    "plastic": {
        "bin": "Dry Recyclable Waste",
        "tip": "Empty and clean plastic containers. Follow local rules for different plastic types.",
        "emoji": "🧴",
    },
    "trash": {
        "bin": "Residual Waste",
        "tip": "This item may not be suitable for standard recycling. Check local waste disposal guidelines.",
        "emoji": "🗑️",
    },
}

# =========================================================
# CHART THEME HELPERS
# =========================================================
CHART_TEMPLATE = "plotly_dark"
CHART_COLORS = ["#22c55e", "#4ade80", "#86efac", "#16a34a", "#34d399", "#a3e635"]

def style_chart(fig, height=310):
    fig.update_layout(
        template=CHART_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#dce5f0", size=11),
        title_font=dict(size=15, color="#f4f7fb"),
        margin=dict(l=12, r=12, t=48, b=12),
        height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.08)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.08)")
    return fig

# =========================================================
# SIDEBAR NAVIGATION
# =========================================================
with st.sidebar:
    st.markdown('<div class="sidebar-brand">♻️ EcoPulse</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-sub">SMART WASTE INTELLIGENCE SYSTEM</div>', unsafe_allow_html=True)
    nav_options = ["🏠  Overview", "📷  Waste Detection", "📊  Analytics", "🕘  History", "🌿  About"]
    requested_page = st.session_state.pop("nav_target", "🏠  Overview")
    default_index = nav_options.index(requested_page) if requested_page in nav_options else 0
    page = st.radio(
        "WORKSPACE",
        nav_options,
        index=default_index,
        label_visibility="visible",
    )
    st.divider()
    st.markdown("**SYSTEM STATUS**")
    st.success("AI model interface ready")
    st.caption("MobileNetV2 · PostgreSQL · Streamlit")   
    st.markdown("---")

# =========================================================
# OVERVIEW
# =========================================================
if page == "🏠  Overview":
    df = get_records()
    total = len(df)
    recyclable = int(df["category"].isin(["cardboard", "glass", "metal", "paper", "plastic"]).sum()) if total else 0
    avg_conf = float(df["confidence"].mean()) if total else 0
    recycle_rate = (recyclable / total * 100) if total else 0

    st.markdown("""
    <div class="hero">
      <div class="eyebrow">SMART WASTE INTELLIGENCE</div>
      <h1>Waste smarter. Live greener.</h1>
      <p>Welcome to EcoPulse — an AI-powered assistant that identifies waste, recommends responsible disposal, and turns classification records into useful insights.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">Your waste overview</div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    metric_data = [
        (m1, "TOTAL CLASSIFIED", f"{total:,}", "Images analyzed"),
        (m2, "RECYCLABLE ITEMS", f"{recyclable:,}", f"{recycle_rate:.1f}% of records"),
        (m3, "AVG. AI CONFIDENCE", f"{avg_conf:.1f}%" if total else "—", "Across saved predictions"),
        (m4, "WASTE CATEGORIES", "06", "Supported by the model"),
    ]
    for col, label, value, note in metric_data:
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
                unsafe_allow_html=True,
            )

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown('<div class="section-title">Start with a quick scan</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="panel">
          <div class="eyebrow">AI WASTE DETECTION</div>
          <h2 style="margin:8px 0 7px;">Know before you throw.</h2>
          <p style="color:#9eacc0;font-size:13px;">Upload a photo and let the EcoPulse classifier identify its category and suggest a disposal route.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📷  Open Waste Detection", use_container_width=True):
            st.session_state["nav_target"] = "📷  Waste Detection"
            st.rerun()
    with right:
        st.markdown('<div class="section-title">Recent activity</div>', unsafe_allow_html=True)
        if df.empty:
            st.markdown('<div class="panel"><p style="color:#9eacc0;">No scans yet. Your latest classifications will appear here.</p></div>', unsafe_allow_html=True)
        else:
            recent = df.head(5)
            for _, row in recent.iterrows():
                category = str(row["category"]).title()
                emoji = waste_info.get(str(row["category"]).lower(), {}).get("emoji", "♻️")
                st.markdown(
                    f'<div class="mini-card" style="min-height:0;padding:12px 15px;margin-bottom:8px;">'
                    f'<span style="font-size:18px;">{emoji}</span> '
                    f'<b style="color:#f4f7fb;">{category}</b>'
                    f'<span style="float:right;color:#86efac;font-size:12px;">{float(row["confidence"]):.1f}%</span>'
                    f'<div style="color:#91a0b4;font-size:10px;margin-top:4px;">{row["created_at"]}</div></div>',
                    unsafe_allow_html=True,
                )

    st.markdown('<div class="section-title">How EcoPulse works</div>', unsafe_allow_html=True)
    a, b, c = st.columns(3)
    steps = [
        (a, "📸", "01 · Upload", "Choose a clear photo of the waste item."),
        (b, "🤖", "02 · Analyze", "The trained AI model predicts its category."),
        (c, "♻️", "03 · Act responsibly", "Use the bin guidance and recycling tip."),
    ]
    for col, icon, title, copy in steps:
        with col:
            st.markdown(
                f'<div class="mini-card"><div class="mini-icon">{icon}</div>'
                f'<div class="mini-title">{title}</div><div class="mini-copy">{copy}</div></div>',
                unsafe_allow_html=True,
            )

# =========================================================
# WASTE DETECTION
# =========================================================
elif page == "📷  Waste Detection":
    st.markdown('<div class="eyebrow">COMPUTER VISION</div>', unsafe_allow_html=True)
    st.title("AI Waste Detection")
    st.caption("Upload a JPG, JPEG, or PNG image to classify the waste item.")

    upload_col, preview_col = st.columns([1, 1], gap="large")
    with upload_col:
        uploaded_file = st.file_uploader("Choose a waste image", type=["jpg", "jpeg", "png"])
        st.markdown("""
        <div class="panel" style="margin-top:12px;">
          <div class="eyebrow">SUPPORTED CLASSES</div>
          <p style="color:#dce5f0;margin:10px 0 0;">📦 Cardboard &nbsp; 🍾 Glass &nbsp; 🥫 Metal<br><br>📄 Paper &nbsp; 🧴 Plastic &nbsp; 🗑️ Trash</p>
        </div>
        """, unsafe_allow_html=True)

    if uploaded_file:
        try:
            image = Image.open(uploaded_file).convert("RGB")
            with preview_col:
                st.markdown('<div class="section-title">Image preview</div>', unsafe_allow_html=True)
                st.image(image, use_container_width=True)
                st.caption(f"Image size: {image.width} × {image.height} px")

            if st.button("✨ Analyze Waste", type="primary", use_container_width=True):
                with st.spinner("EcoPulse is analyzing the image..."):
                    model, classes = load_model()
                    resized = image.resize((224, 224))
                    arr = np.asarray(resized, dtype=np.float32)
                    arr = np.expand_dims(arr, axis=0)
                    predictions = model.predict(arr, verbose=0)[0]

                index = int(np.argmax(predictions))
                category = str(classes[index]).lower()
                confidence = float(predictions[index]) * 100

                if confidence < 55:
                    st.warning(f"Low confidence ({confidence:.1f}%). Try a clearer image with the waste item centered.")
                elif category not in waste_info:
                    st.warning("The model returned an unsupported category.")
                else:
                    info = waste_info[category]
                    save_record(category, confidence)
                    st.markdown('<div class="section-title">Detection result</div>', unsafe_allow_html=True)
                    result_col, advice_col = st.columns([1, 1], gap="large")
                    with result_col:
                        st.markdown(
                            f'<div class="metric-card"><div class="metric-label">PREDICTED CATEGORY</div>'
                            f'<div class="metric-value">{info["emoji"]} {category.title()}</div>'
                            f'<div class="metric-note">AI confidence · {confidence:.2f}%</div></div>',
                            unsafe_allow_html=True,
                        )
                        st.progress(min(confidence / 100, 1.0))
                    with advice_col:
                        st.markdown(
                            f'<div class="panel"><div class="eyebrow">RECOMMENDED DISPOSAL</div>'
                            f'<h3 style="margin:8px 0;">{info["bin"]}</h3>'
                            f'<p style="color:#aab7c8;font-size:13px;">{info["tip"]}</p></div>',
                            unsafe_allow_html=True,
                        )
                    st.success("Prediction saved to your EcoPulse history.")

                    result_df = pd.DataFrame({
                        "Category": classes,
                        "Confidence": np.asarray(predictions) * 100,
                    }).sort_values("Confidence", ascending=True)
                    fig = px.bar(
                        result_df, x="Confidence", y="Category", orientation="h",
                        title="Model prediction breakdown",
                        color="Confidence", color_continuous_scale=["#52647f", "#22c55e"],
                    )
                    st.plotly_chart(style_chart(fig, 300), use_container_width=True)
        except Exception as error:
            st.error(f"Prediction error: {error}")
    else:
        with preview_col:
            st.markdown("""
            <div class="panel" style="min-height:290px;display:flex;flex-direction:column;justify-content:center;text-align:center;">
              <div style="font-size:48px;">♻️</div>
              <h3 style="margin:10px 0 5px;">Your scan preview appears here</h3>
              <p style="color:#9eacc0;font-size:13px;">Upload an image to begin AI waste classification.</p>
            </div>
            """, unsafe_allow_html=True)

# =========================================================
# ANALYTICS
# =========================================================
elif page == "📊  Analytics":
    st.markdown('<div class="eyebrow">DATA INSIGHTS</div>', unsafe_allow_html=True)
    st.title("Waste Analytics")
    st.caption("Explore classification patterns from your saved EcoPulse scans.")
    df = get_records()

    if df.empty:
        st.info("No records yet. Visit Waste Detection and analyze an image to start building your analytics.")
    else:
        total = len(df)
        avg_conf = df["confidence"].mean()
        unique = df["category"].nunique()
        recyclable = int(df["category"].isin(["cardboard", "glass", "metal", "paper", "plastic"]).sum())
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total scans", f"{total:,}")
        k2.metric("Average confidence", f"{avg_conf:.1f}%")
        k3.metric("Categories found", f"{unique}/6")
        k4.metric("Recyclable classifications", f"{recyclable:,}")

        counts = df["category"].value_counts().rename_axis("Category").reset_index(name="Count")
        pie_col, bar_col = st.columns(2, gap="large")
        with pie_col:
            fig = px.pie(counts, names="Category", values="Count", hole=.62,
                         title="Waste composition", color_discrete_sequence=CHART_COLORS)
            fig.update_traces(textposition="outside", textinfo="percent+label")
            st.plotly_chart(style_chart(fig, 350), use_container_width=True)
        with bar_col:
            fig = px.bar(counts.sort_values("Count"), x="Count", y="Category",
                         orientation="h", title="Category comparison",
                         color="Count", color_continuous_scale=["#52647f", "#22c55e"])
            st.plotly_chart(style_chart(fig, 350), use_container_width=True)

        df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
        daily = (df.dropna(subset=["created_at"])
                   .groupby(df["created_at"].dt.date)
                   .size().reset_index(name="Items"))
        daily.columns = ["Date", "Items"]
        if not daily.empty:
            line = px.line(daily, x="Date", y="Items", markers=True,
                           title="Daily classification activity")
            line.update_traces(line_color="#22c55e", line_width=3, marker_size=8)
            st.plotly_chart(style_chart(line, 330), use_container_width=True)

# =========================================================
# HISTORY
# =========================================================
elif page == "🕘  History":
    st.markdown('<div class="eyebrow">YOUR ACTIVITY</div>', unsafe_allow_html=True)
    st.title("Classification History")
    st.caption("Review and export previously analyzed waste items.")
    df = get_records()
    if df.empty:
        st.info("No history available yet. Your completed scans will appear here.")
    else:
        st.metric("Saved classifications", f"{len(df):,}")
        display_df = df.copy()
        display_df["category"] = display_df["category"].str.title()
        display_df["confidence"] = display_df["confidence"].map(lambda value: f"{value:.2f}%")
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download CSV Report",
            data=csv_data,
            file_name="ecopulse_report.csv",
            mime="text/csv",
        )

# =========================================================
# ABOUT
# =========================================================
elif page == "🌿  About":
    st.markdown('<div class="eyebrow">THE PROJECT</div>', unsafe_allow_html=True)
    st.title("About EcoPulse")
    st.markdown("""
    <div class="hero">
      <h1 style="font-size:30px;">Technology for a cleaner tomorrow.</h1>
      <p>EcoPulse is an AI-powered waste classification and analytics application designed to support better waste segregation and environmental awareness.</p>
    </div>
    """, unsafe_allow_html=True)
    x, y = st.columns(2, gap="large")
    with x:
        st.markdown('<div class="panel"><h3>Project objectives</h3><p style="color:#aab7c8;line-height:1.9;">♻️ Identify six common waste categories.<br>🤖 Use a trained image classification model.<br>🧭 Recommend suitable disposal guidance.<br>📊 Track classification activity through analytics.<br>🗃️ Store results for later review.</p></div>', unsafe_allow_html=True)
    with y:
        st.markdown('<div class="panel"><h3>Technology stack</h3><p style="color:#aab7c8;line-height:1.9;">Python · TensorFlow · MobileNetV2<br>Streamlit · SQLite · Pandas<br>NumPy · Pillow · Plotly</p></div>', unsafe_allow_html=True)
