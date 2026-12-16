from pathlib import Path
from html import escape
import hashlib

import streamlit as st
import plotly.graph_objects as go

from modules.data_cleaning import (
    load_data,
    get_dataset_summary,
)

from modules.quality_page import render_quality_page
from modules.analytics_page import render_analytics_page
from modules.sql_page import render_sql_page
from modules.business_page import render_business_page
from modules.ai_page import render_ai_page
from modules.insights_page import render_insights_page
from modules.forecasting_page import render_forecasting_page


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="InsightAI | Intelligent Analytics",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent


# ==========================================
# GLOBAL STYLES
# ==========================================

css_path = BASE_DIR / "assets" / "styles.css"

if css_path.exists():
    st.html(
        f"<style>"
        f"{css_path.read_text(encoding='utf-8-sig')}"
        f"</style>"
    )


# ==========================================
# ANIMATED CURSOR TRAIL
# ==========================================

# Only trusted, bundled JavaScript is executed here.
# Older Streamlit versions simply omit the optional effect.
import inspect

if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
    st.html("""
    <script>
    (() => {
        if (window.__insightaiSparkleInstalled) return;
        window.__insightaiSparkleInstalled = true;
        const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
        const colors = ['#7C3AED', '#A78BFA', '#C4B5FD', '#6366F1'];
        let last = 0, lastX = null, lastY = null, count = 0;
        document.addEventListener('pointermove', (event) => {
            if (event.pointerType !== 'mouse' || reducedMotion.matches) return;
            const now = performance.now();
            if (now - last < 25 || count >= 40) return;
            if (lastX !== null && Math.hypot(event.clientX-lastX, event.clientY-lastY) < 5) return;
            last = now; lastX = event.clientX; lastY = event.clientY;
            const particle = document.createElement('span');
            const color = colors[Math.floor(Math.random()*colors.length)];
            particle.className = 'insightai-sparkle';
            particle.textContent = Math.random() > .45 ? '✦' : '•';
            particle.setAttribute('aria-hidden', 'true');
            Object.assign(particle.style, {
                left: event.clientX + 'px', top: event.clientY + 'px',
                fontSize: (5 + Math.random()*7) + 'px', color,
                textShadow: '0 0 6px '+color+', 0 0 12px '+color
            });
            particle.style.setProperty('--sparkle-x', (Math.random()*32-16)+'px');
            particle.style.setProperty('--sparkle-y', (Math.random()*32-16)+'px');
            document.body.appendChild(particle);
            count++;
            setTimeout(() => { particle.remove(); count--; }, 700);
        }, {passive: true});
    })();
    </script>
    """, unsafe_allow_javascript=True)


# ==========================================
# ROYAL LAVENDER OVERVIEW STYLES
# ==========================================

st.html("""
<style>
.block-container {max-width:1500px;padding-top:4rem;padding-bottom:2rem;}
.hero-panel {padding:32px 36px;margin-bottom:8px;background:linear-gradient(120deg,#4C1D95,#4338CA);}
.hero-title {color:#FFFFFF;font-size:clamp(2rem,3.5vw,3.2rem);margin-bottom:10px;}
.hero-description {color:#EDE9FE;max-width:720px;}
.hero-accent {background-image:linear-gradient(90deg,#FFFFFF,#C7D2FE);}
.hero-panel .eyebrow {color:#EDE9FE;background:#FFFFFF18;border-color:#FFFFFF40;}
.st-key-upload_panel,.st-key-connection_panel,.st-key-composition_panel,.st-key-health_panel {
    background:linear-gradient(135deg,#EDE9FE,#E0E7FF) !important;
    border:1px solid #C4B5FD !important;border-radius:22px;padding:22px;
    box-shadow:0 8px 26px #4C1D9510;
}
.overview-kicker {color:#6D28D9;font-size:10px;font-weight:800;letter-spacing:1.8px;margin-bottom:7px;}
.overview-heading {font-family:Outfit,sans-serif;color:#312E81;font-size:25px;font-weight:750;letter-spacing:-.7px;margin-bottom:6px;}
.overview-description {color:#514477;font-size:13px;line-height:1.7;margin-bottom:14px;}
.upload-icon,.connection-icon,.waiting-orb {display:flex;align-items:center;justify-content:center;width:48px;height:48px;border-radius:14px;background:#DDD6FE;color:#6D28D9;font-size:26px;flex-shrink:0;}
.upload-icon {margin-bottom:13px;}
[data-testid="stFileUploaderDropzone"] {background:#F5F3FF !important;border:2px dashed #A78BFA !important;border-radius:16px;padding:20px;}
[data-testid="stFileUploaderDropzone"]:hover {border-color:#7C3AED !important;background:#EDE9FE !important;}
.connection-card {background:linear-gradient(125deg,#DDD6FE,#C7D2FE);border:1px solid #C4B5FD;border-radius:18px;padding:22px;}
.connection-top {display:flex;align-items:center;gap:13px;margin-bottom:14px;}
.connection-icon {color:#047857;background:#EDE9FE;}
.connection-details {min-width:0;}
.connection-status {display:flex;align-items:center;gap:7px;color:#047857;font-size:10px;font-weight:800;letter-spacing:.7px;margin-bottom:5px;}
.live-dot {width:8px;height:8px;background:#059669;border-radius:50%;flex-shrink:0;}
.connection-name {font-family:Outfit,sans-serif;color:#312E81;font-size:22px;font-weight:750;overflow-wrap:anywhere;}
.connection-message {color:#514477;font-size:13px;line-height:1.6;}
.st-key-disconnect_dataset button {background:#DDD6FE !important;border:1px solid #A78BFA !important;box-shadow:none !important;}
.st-key-disconnect_dataset button p {color:#4C1D95 !important;}
.waiting-card,.empty-workspace {text-align:center;background:linear-gradient(135deg,#EDE9FE,#E0E7FF);border:1px dashed #A78BFA;border-radius:20px;padding:28px 20px;}
.waiting-orb {margin:0 auto 14px;}
.waiting-title,.empty-workspace-title {font-family:Outfit,sans-serif;color:#312E81;font-size:23px;font-weight:750;margin-bottom:8px;}
.waiting-text,.empty-workspace-text {color:#514477;font-size:14px;line-height:1.7;}
.waiting-badge {display:inline-block;color:#5B21B6;background:#DDD6FE;border-radius:20px;padding:7px 13px;margin-top:15px;font-size:10px;font-weight:750;letter-spacing:1px;}
.empty-workspace {margin-top:12px;padding:34px 24px;}
.empty-workspace-icon {color:#7C3AED;font-size:38px;margin-bottom:10px;}
.health-item {display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0 4px;}
.health-label {color:#514477;font-size:13px;font-weight:650;}
.health-value {color:#4C1D95;font-size:14px;font-weight:800;}
.health-track {height:9px;border-radius:20px;background:#C7D2FE;overflow:hidden;margin:8px 0 17px;}
.health-fill {height:100%;border-radius:20px;background:linear-gradient(90deg,#7C3AED,#4F46E5);}
.st-key-composition_panel [data-testid="stPlotlyChart"] {background:transparent !important;border:none !important;box-shadow:none !important;padding:0;}
.overview-footer {text-align:center;color:#65528C;font-size:11px;font-weight:650;letter-spacing:1px;margin-top:24px;padding:18px 0;border-top:1px solid #C4B5FD;}
.sidebar-dataset {background:#39275F;border:1px solid #63518B;border-radius:14px;padding:14px;color:#EDE9FE;overflow-wrap:anywhere;}
.sidebar-status {color:#A7F3D0;font-size:10px;font-weight:800;letter-spacing:1px;margin-bottom:7px;}
.sidebar-filename {color:#F5F3FF;font-size:14px;font-weight:700;}
.sidebar-meta {color:#C4B5FD;font-size:11px;margin-top:7px;}
@media(max-width:768px) {.hero-panel{padding:24px}.overview-heading{font-size:21px}.st-key-upload_panel,.st-key-connection_panel,.st-key-composition_panel,.st-key-health_panel{padding:14px}.connection-name{font-size:19px}}
</style>
""")


# ==========================================
# NAVIGATION
# ==========================================

PAGES = {
    "Overview": "⌂   Overview",
    "Data Quality": "◇   Data Quality",
    "Analytics": "▥   Analytics",
    "Business Intelligence": "◉   Business Intelligence",
    "SQL Playground": "▤   SQL Playground",
    "AI Assistant": "✦   AI Assistant",
    "AI Insights Studio": "✧   AI Insights Studio",
    "Forecasting": "↗   Forecasting",
}


# ==========================================
# SESSION STATE
# ==========================================

if "connected_upload" not in st.session_state:
    st.session_state["connected_upload"] = None

if "uploader_generation" not in st.session_state:
    st.session_state["uploader_generation"] = 0


DATASET_STATE_KEYS = [
    "dataset_id",
    "cleaned_df",
    "cleaning_report",
    "sql_result",
    "sql_editor",
    "active_data_version",
    "analytics_currency_source",
    "analytics_currency_target",
    "analytics_fx_mode",
    "analysis_source_id",
    "ai_dataset_id",
    "ai_messages",
    "ai_external_consent",
    "insights_dataset_id",
    "insights_context",
    "insights_report",
    "insights_report_type",
    "insights_external_consent",
    "forecast_dataset_id",
    "forecast_result",
    "forecast_horizon",
    "forecast_model",
]


def clear_dataset_state():

    for key in list(st.session_state):
        if key.startswith("analytics_fx_manual_"):
            st.session_state.pop(key, None)

    for key in DATASET_STATE_KEYS:
        st.session_state.pop(key, None)


# ==========================================
# DATASET CONNECTION
# ==========================================

def connect_uploaded_dataset():

    widget_key = (
        f"dataset_upload_"
        f"{st.session_state['uploader_generation']}"
    )

    uploaded_file = st.session_state.get(widget_key)

    if uploaded_file is None:

        disconnect_dataset()

        return

    try:

        uploaded_file.seek(0)

        new_df = load_data(uploaded_file)

        if new_df.empty:
            raise ValueError(
                "The uploaded dataset contains no records."
            )

        if len(new_df.columns) == 0:
            raise ValueError(
                "The uploaded dataset contains no columns."
            )

        file_hash = hashlib.sha256(
            uploaded_file.getvalue()
        ).hexdigest()

        clear_dataset_state()

        st.session_state["connected_upload"] = {
            "dataframe": new_df,
            "name": uploaded_file.name,
            "id": f"{uploaded_file.name}:{file_hash}",
            "source": "upload",
        }

        st.session_state.pop("upload_error", None)

    except Exception as error:

        clear_dataset_state()

        st.session_state["connected_upload"] = None

        st.session_state["upload_error"] = str(error)


# ==========================================
# DISCONNECT DATASET
# ==========================================

def disconnect_dataset():

    st.session_state["connected_upload"] = None

    st.session_state["uploader_generation"] += 1

    st.session_state.pop("upload_error", None)

    clear_dataset_state()


def navigate_to_overview():

    st.session_state["workspace_navigation"] = "Overview"


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.html("""
    <div class="brand-name">
        ✦ Insight<span class="brand-accent">AI.</span>
    </div>

    <div class="brand-tagline">
        Turn data into decisions.
    </div>
    """)

    st.divider()

    st.caption("YOUR WORKSPACE")

    page = st.radio(
        "Navigation",
        options=list(PAGES.keys()),
        format_func=lambda name: PAGES[name],
        label_visibility="collapsed",
        key="workspace_navigation",
    )


# ==========================================
# CURRENT DATASET
# ==========================================

connected = st.session_state["connected_upload"]


# ==========================================
# OVERVIEW HERO
# ==========================================

if page == "Overview":

    st.html("""
    <div class="hero-panel">

        <div class="eyebrow">
            INTELLIGENT ANALYTICS WORKSPACE
        </div>

        <div class="hero-title">
            Intelligence meets data.<br>
            <span class="hero-accent">
                Explore. Understand. Predict.
            </span>
        </div>

        <div class="hero-description">
            Transform raw data into actionable insights with analytics,
            business intelligence and predictive forecasting.
        </div>

    </div>
    """)

    upload_col, connection_col = st.columns(
        [1.15, 1],
        gap="medium",
    )

    # ======================================
    # UPLOAD PANEL
    # ======================================

    with upload_col:

        with st.container(
            border=True,
            key="upload_panel",
        ):

            st.html("""
            <div class="upload-icon">↥</div>

            <div class="overview-kicker">
                GET STARTED
            </div>

            <div class="overview-heading">
                Upload your dataset
            </div>

            <div class="overview-description">
                Upload your CSV or Excel file
                and unlock intelligent analytics.
            </div>
            """)

            st.file_uploader(
                "Upload or replace dataset",
                type=["csv", "xlsx"],
                label_visibility="collapsed",
                key=(
                    f"dataset_upload_"
                    f"{st.session_state['uploader_generation']}"
                ),
                on_change=connect_uploaded_dataset,
            )

            st.caption(
                "CSV and Excel supported · Up to 100 MB"
            )

            if st.session_state.get("upload_error"):

                st.error(
                    "Unable to connect dataset: "
                    + st.session_state["upload_error"]
                )

    # ======================================
    # CONNECTION PANEL
    # ======================================

    with connection_col:

        with st.container(
            border=True,
            key="connection_panel",
        ):

            st.html("""
            <div class="overview-kicker">
                DATA CONNECTION
            </div>

            <div class="overview-heading">
                Your active dataset
            </div>
            """)

            if connected is not None:

                filename = escape(
                    str(connected["name"])
                )

                source_message = "Your dataset is ready for analysis."

                st.html(f"""
                <div class="connection-card">

                    <div class="connection-top">

                        <div class="connection-icon">
                            ✓
                        </div>

                        <div class="connection-details">

                            <div class="connection-status">
                                <span class="live-dot"></span>
                                CONNECTED SUCCESSFULLY
                            </div>

                            <div class="connection-name">
                                {filename}
                            </div>

                        </div>

                    </div>

                    <div class="connection-message">
                        {source_message}
                    </div>



                </div>
                """)

                st.button(
                    "Disconnect dataset",
                    on_click=disconnect_dataset,
                    use_container_width=True,
                    key="disconnect_dataset",
                )

            else:

                st.html("""
                <div class="waiting-card">

                    <div class="waiting-orb">
                        ◇
                    </div>

                    <div class="waiting-title">
                        Waiting for your data
                    </div>

                    <div class="waiting-text">
                        Upload a dataset to begin
                        your analysis.
                    </div>

                    <div class="waiting-badge">
                        NO DATASET CONNECTED
                    </div>

                </div>
                """)


# ==========================================
# EMPTY DATASET STATE
# ==========================================

if connected is None:

    with st.sidebar:

        st.divider()

        st.caption("DATA CONNECTION")

        st.html("""<div class="sidebar-dataset">◇ No dataset connected</div>""")

    st.html("""
    <div class="empty-workspace">

        <div class="empty-workspace-icon">
            ✧
        </div>

        <div class="empty-workspace-title">
            Start with a dataset
        </div>

        <div class="empty-workspace-text">
            Every great discovery begins with data.<br>
            Connect a dataset to unlock analytics,
            business intelligence, AI insights
            and predictive forecasting.
        </div>

    </div>
    """)

    if page != "Overview":

        st.button(
            "↥ Go to Overview and upload data",
            on_click=navigate_to_overview,
            key="empty_go_overview",
        )

    st.stop()


# ==========================================
# LOAD CONNECTED DATASET
# ==========================================

df = connected["dataframe"]

dataset_name = connected["name"]

dataset_id = connected["id"]

if st.session_state.get("dataset_id") != dataset_id:

    clear_dataset_state()

    st.session_state["dataset_id"] = dataset_id


# ==========================================
# SIDEBAR DATASET INFORMATION
# ==========================================

with st.sidebar:

    st.divider()

    st.caption("DATASET VERSION")

    available_versions = ["Original Dataset"]

    if "cleaned_df" in st.session_state:

        available_versions.append(
            "Cleaned Dataset"
        )

    if (
        st.session_state.get("active_data_version")
        not in available_versions
    ):

        st.session_state["active_data_version"] = (
            available_versions[-1]
        )

    selected_version = st.selectbox(
        "Active version",
        available_versions,
        label_visibility="collapsed",
        key="active_data_version",
    )

    st.divider()

    st.caption("CONNECTED DATASET")

    safe_dataset_name = escape(
        str(dataset_name)
    )

    st.html(f"""
    <div class="sidebar-dataset">
        <div class="sidebar-status">● CONNECTED</div>
        <div class="sidebar-filename">{safe_dataset_name}</div>
        <div class="sidebar-meta">{len(df):,} records · {len(df.columns)} columns</div>
    </div>
    """)

    st.divider()

    st.caption("✦ InsightAI · Version 1.0")


# ==========================================
# ACTIVE DATA VERSION
# ==========================================

if selected_version == "Cleaned Dataset":

    active_df = st.session_state["cleaned_df"]

else:

    active_df = df


source_hash = hashlib.sha256(
    active_df.to_csv(index=False).encode("utf-8")
).hexdigest()

analysis_source_id = (
    dataset_id
    + selected_version
    + source_hash
)


# ==========================================
# RESET ANALYSIS STATE
# ==========================================

if (
    st.session_state.get("analysis_source_id")
    != analysis_source_id
):

    reset_analysis_keys = [
        "sql_result",
        "ai_dataset_id",
        "ai_messages",
        "ai_external_consent",
        "insights_dataset_id",
        "insights_context",
        "insights_report",
        "insights_report_type",
        "insights_external_consent",
        "forecast_dataset_id",
        "forecast_result",
    ]

    for key in reset_analysis_keys:

        st.session_state.pop(key, None)

    st.session_state["analysis_source_id"] = (
        analysis_source_id
    )


# ==========================================
# DATASET SUMMARY
# ==========================================

summary = get_dataset_summary(active_df)


# ==========================================
# COMPOSITION DONUT CHART
# ==========================================

def create_composition_chart(summary):

    fig = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Numeric",
                    "Non-Numeric",
                ],
                values=[
                    int(summary["numeric_columns"]),
                    int(summary["non_numeric_columns"]),
                ],
                hole=0.73,
                sort=False,
                direction="clockwise",
                marker=dict(
                    colors=[
                        "#7C3AED",
                        "#818CF8",
                    ],
                    line=dict(
                        color="#EDE9FE",
                        width=4,
                    ),
                ),
                textinfo="none",
                hovertemplate=(
                    "%{label}<br>"
                    "%{value} columns<br>"
                    "%{percent}"
                    "<extra></extra>"
                ),
            )
        ]
    )

    fig.add_annotation(
        x=0.5,
        y=0.55,
        text=f"<b>{summary['columns']}</b>",
        showarrow=False,
        font=dict(
            size=38,
            color="#312E81",
        ),
    )

    fig.add_annotation(
        x=0.5,
        y=0.40,
        text="Total Columns",
        showarrow=False,
        font=dict(
            size=12,
            color="#514477",
        ),
    )

    fig.update_layout(
        height=255,
        margin=dict(
            l=10,
            r=10,
            t=10,
            b=30,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Outfit, Segoe UI, sans-serif",
            color="#312E81",
            size=12,
        ),
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.08,
        ),
        showlegend=True,
    )

    return fig


# ==========================================
# OVERVIEW DASHBOARD
# ==========================================

if page == "Overview":

    st.html("""
    <div class="section-title">
        Your dataset at a glance
    </div>
    """)

    st.caption(
        f"Currently exploring: {dataset_name} "
        f"· {selected_version}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Records",
        f"{summary['rows']:,}",
    )

    col2.metric(
        "Total Columns",
        summary["columns"],
    )

    col3.metric(
        "Missing Values",
        f"{summary['missing_values']:,}",
    )

    col4.metric(
        "Duplicate Rows",
        f"{summary['duplicates']:,}",
    )

    composition_col, health_col = st.columns(
        2,
        gap="medium",
    )

    # ======================================
    # COMPOSITION
    # ======================================

    with composition_col:

        with st.container(
            border=True,
            key="composition_panel",
        ):

            st.html("""
            <div class="overview-kicker">
                UNDERSTAND YOUR DATA
            </div>

            <div class="overview-heading">
                Dataset composition
            </div>

            <div class="overview-description">
                A breakdown of numerical and
                non-numerical attributes.
            </div>
            """)

            if summary["columns"] > 0:

                st.plotly_chart(
                    create_composition_chart(summary),
                    use_container_width=True,
                    config={
                        "displayModeBar": False,
                        "responsive": True,
                    },
                    key="overview_composition",
                    theme=None,
                )

            else:

                st.info("No columns to display.")

    # ======================================
    # HEALTH SNAPSHOT
    # ======================================

    with health_col:

        with st.container(
            border=True,
            key="health_panel",
        ):

            st.html("""
            <div class="overview-kicker">
                DATA QUALITY SNAPSHOT
            </div>

            <div class="overview-heading">
                Data health snapshot
            </div>

            <div class="overview-description">
                Check completeness and uniqueness
                before starting your analysis.
            </div>
            """)

            rows = int(summary["rows"])

            columns = int(summary["columns"])

            missing = int(summary["missing_values"])

            duplicates = int(summary["duplicates"])

            total_cells = rows * columns

            completeness = (
                100 * (1 - missing / total_cells)
                if total_cells > 0
                else None
            )

            uniqueness = (
                100 * (1 - duplicates / rows)
                if rows > 0
                else None
            )

            for label, value in [
                ("Data completeness", completeness),
                ("Record uniqueness", uniqueness),
            ]:

                if value is None:

                    st.caption(
                        f"{label}: unavailable"
                    )

                    continue

                st.html(f"""
                <div class="health-item">

                    <span class="health-label">
                        {label}
                    </span>

                    <span class="health-value">
                        {value:.1f}%
                    </span>

                </div>

                <div class="health-track">
                    <div class="health-fill"
                         style="width:{value:.2f}%">
                    </div>
                </div>
                """)

            if (
                total_cells > 0
                and missing == 0
                and duplicates == 0
            ):

                st.success(
                    "No missing values or exact "
                    "duplicate rows detected."
                )

            elif total_cells > 0:

                st.warning(
                    "Some data quality issues were found. "
                    "Visit Data Quality for a closer look."
                )

            else:

                st.info(
                    "No records available to assess."
                )

            st.caption(
                "Visit Data Quality for detailed "
                "validation and cleaning."
            )

    st.html("""
    <div class="overview-footer">
        ✦ INSIGHTAI &nbsp; · &nbsp;
        EXPLORE. UNDERSTAND. PREDICT.
    </div>
    """)


# ==========================================
# DATA QUALITY
# ==========================================

elif page == "Data Quality":

    render_quality_page(df)


# ==========================================
# ANALYTICS
# ==========================================

elif page == "Analytics":

    render_analytics_page(active_df, is_sample=False)


# ==========================================
# BUSINESS INTELLIGENCE
# ==========================================

elif page == "Business Intelligence":

    render_business_page(active_df)


# ==========================================
# SQL PLAYGROUND
# ==========================================

elif page == "SQL Playground":

    render_sql_page(active_df)


# ==========================================
# AI ASSISTANT
# ==========================================

elif page == "AI Assistant":

    render_ai_page(active_df)


# ==========================================
# AI INSIGHTS STUDIO
# ==========================================

elif page == "AI Insights Studio":

    render_insights_page(active_df)


# ==========================================
# FORECASTING
# ==========================================

elif page == "Forecasting":

    render_forecasting_page(active_df)
