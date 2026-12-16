
import hashlib

import streamlit as st

from modules.ai_insights import (
    REPORT_TYPES,
    build_insights_context,
    generate_business_report,
    export_business_report,
)


# ==========================================
# AI INSIGHTS STUDIO STYLING
# ==========================================

def apply_insights_styles():

    st.html("""
        <style>
        .insights-header {
            background: linear-gradient(115deg,#3B1D75,#6D28D9,#4F46E5) !important;
            border: 1px solid #A78BFA; border-radius: 24px;
            padding: 30px; margin-bottom: 22px;
            box-shadow: 0 12px 32px rgba(76,29,149,.15);
        }
        .insights-eyebrow { color: #DDD6FE !important; font-size: 11px; font-weight: 750; letter-spacing: 2px; text-transform: uppercase; }
        .insights-title { color: #FFFFFF !important; font-family: Outfit,sans-serif; font-size: clamp(27px,4vw,36px); font-weight: 750; margin: 8px 0; }
        .insights-subtitle { color: #E0E7FF !important; font-size: 15px; line-height: 1.8; }
        .insights-section-title { color: #312E81 !important; font-family: Outfit,sans-serif; font-size: 23px; font-weight: 750; margin: 12px 0 14px; }
        .insights-empty { text-align: center; padding: 45px 20px; border: 1px dashed #A78BFA; border-radius: 20px; background: linear-gradient(145deg,#EDE9FE,#E0E7FF) !important; }
        .insights-empty-icon { color: #7C3AED; font-size: 48px; margin-bottom: 12px; }
        .insights-empty-title { color: #312E81 !important; font-size: 24px; font-weight: 700; }
        .insights-empty-description { color: #65558A !important; font-size: 14px; line-height: 1.8; max-width: 550px; margin: 12px auto; }
        .insights-footer { color: #65558A !important; text-align: center; font-size: 12px; padding: 20px; border-top: 1px solid #D8CCF4; margin-top: 24px; }
        [class*="st-key-insights_risk_"], [class*="st-key-insights_opportunity_"], .st-key-insights_configuration, .st-key-insights_report_body {
            background: linear-gradient(145deg,#F0EAFF,#E5E7FF) !important;
            border: 1px solid #D8CCF4 !important; border-radius: 20px; padding: 20px;
            box-shadow: 0 8px 25px rgba(76,29,149,.07);
        }
        .st-key-insights_report_body [data-testid="stMarkdownContainer"] { color: #312E81; line-height: 1.8; }
        .st-key-insights_report_body h1, .st-key-insights_report_body h2, .st-key-insights_report_body h3, .st-key-insights_report_body strong { color: #5B21B6; }
        .st-key-generate_insights_report button { background: linear-gradient(120deg,#7C3AED,#4F46E5) !important; color: white !important; border-radius: 12px; }
        .st-key-generate_insights_report button:not(:disabled) p { color: white !important; font-weight: 700; }
        .st-key-generate_insights_report button:disabled { opacity: .5; }
        @media (max-width: 640px) {
            .insights-header { padding: 20px; }
            .insights-empty-title { font-size: 21px; }
        }
        </style>
    """)


# ==========================================
# REPORT DESCRIPTIONS
# ==========================================

REPORT_DESCRIPTIONS = {

    "Complete Dataset Report": (
        "A comprehensive analysis covering business "
        "statistics, patterns, risks, analytical "
        "opportunities and strategic recommendations."
    ),

    "Executive Summary": (
        "A concise overview of the most important "
        "dataset findings for the reader."
    ),

    "Risk Intelligence": (
        "A focused report on data quality and supported "
        "risks, including financial risks where relevant."
    ),

    "Analytical Opportunities": (
        "Explore meaningful patterns and "
        "areas for further investigation."
    ),

    "Strategic Action Plan": (
        "A prioritized set of practical actions "
        "based on calculated dataset findings."
    )
}


# ==========================================
# DATASET IDENTITY
# ==========================================

def get_insights_dataset_id(df):

    dataset_bytes = df.to_csv(
        index=False
    ).encode("utf-8")

    return hashlib.sha256(
        dataset_bytes
    ).hexdigest()


# ==========================================
# RISK INTELLIGENCE CARDS
# ==========================================

def render_risk_cards(risks):

    st.html("""
        <div class="insights-section-title">
            Risk Intelligence
        </div>
    """)

    st.caption(
        "Automatically detected using Python "
        "and predefined analytical rules."
    )

    if not risks:

        st.info(
            "No risk indicators were detected "
            "by the currently supported rules. "
            "This does not guarantee that the "
            "dataset is free of issues."
        )

        return

    for index, risk in enumerate(risks):

        with st.container(border=True, key=f"insights_risk_{index}"):

            title_col, severity_col = st.columns(
                [4, 1]
            )

            with title_col:

                st.markdown(
                    f"#### {risk['title']}"
                )

            with severity_col:

                severity = risk.get(
                    "severity",
                    "Unknown"
                )

                if severity == "High":

                    st.error("High")

                elif severity == "Medium":

                    st.warning("Medium")

                else:

                    st.info(severity)

            st.markdown(
                f"**Finding:** {risk['finding']}"
            )

            st.markdown(
                f"**Recommendation:** "
                f"{risk['recommendation']}"
            )

    st.caption(
        "Risk indicators may overlap. "
        "Financial losses, where applicable, should not be added together. "
        "Severity labels are heuristic indicators, "
        "not validated risk ratings."
    )


# ==========================================
# GROWTH OPPORTUNITY CARDS
# ==========================================

def render_opportunity_cards(opportunities):

    st.html("""
        <div class="insights-section-title">
            Analytical Opportunities
        </div>
    """)

    st.caption(
        "Potential opportunities identified "
        "from calculated dataset statistics."
    )

    if not opportunities:

        st.info(
            "No opportunities were identified "
            "by the currently supported rules."
        )

        return

    for index, opportunity in enumerate(opportunities):

        with st.container(border=True, key=f"insights_opportunity_{index}"):

            st.markdown(
                f"#### 📈 {opportunity['title']}"
            )

            st.markdown(
                f"**Finding:** "
                f"{opportunity['finding']}"
            )

            st.markdown(
                f"**Recommended action:** "
                f"{opportunity['recommendation']}"
            )

    st.caption(
        "These findings identify potential areas "
        "for investigation, not guaranteed "
        "improvements."
    )


# ==========================================
# AI REPORT DISPLAY
# ==========================================

def render_generated_report(result):

    if not result:

        st.html("""
            <div class="insights-empty">

                <div class="insights-empty-icon">
                    ✦
                </div>

                <div class="insights-empty-title">
                    Intelligence awaits.
                </div>

                <div class="insights-empty-description">
                    Select a report type and generate
                    your AI-powered dataset intelligence
                    report to discover meaningful insights
                    and actionable recommendations.
                </div>

            </div>
        """)

        return

    if not result.get("success"):

        st.error(
            result.get(
                "error",
                "Unable to generate the report."
            )
        )

        return

    # --------------------------------------
    # Report Metadata
    # --------------------------------------

    st.html("""
        <div class="insights-section-title">
            Your Dataset Intelligence Report
        </div>
    """)

    if result.get("truncated"):

        st.warning(
            "The AI report may be incomplete "
            "because it reached its output limit."
        )

    else:

        st.success(
            "Dataset intelligence report generated."
        )

    col1, col2 = st.columns(2)

    with col1:

        st.caption("REPORT TYPE")

        st.markdown(
            f"**{result['report_type']}**"
        )

    with col2:

        st.caption("AI MODEL")

        st.markdown(
            f"**{result['model']}**"
        )

    st.caption(
        f"Generated at (UTC): "
        f"{result['generated_at']}"
    )

    st.divider()

    # --------------------------------------
    # Generated Markdown Report
    # --------------------------------------

    with st.container(border=True, key="insights_report_body"):

        st.markdown(
            result["report"]
        )

    st.divider()

    # --------------------------------------
    # Download and Clear Controls
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(
            label="⬇ Download Intelligence Report",
            data=export_business_report(result),
            file_name=(
                "insightai_dataset_report.md"
            ),
            mime="text/markdown",
            use_container_width=True,
            key="download_insights_report"
        )

    with col2:

        if st.button(
            "Clear Report",
            use_container_width=True,
            key="clear_insights_report"
        ):

            st.session_state[
                "insights_report"
            ] = None

            st.rerun()

    st.caption(
        "AI-generated reports may contain "
        "inaccuracies. Verify important findings "
        "before making decisions."
    )


# ==========================================
# MAIN AI INSIGHTS STUDIO
# ==========================================

def render_insights_page(df):

    apply_insights_styles()

    if df is None or df.empty:

        st.warning(
            "Please upload a valid dataset "
            "to access AI Insights Studio."
        )

        return

    # --------------------------------------
    # Dataset and Session State
    # --------------------------------------

    dataset_id = get_insights_dataset_id(df)

    if st.session_state.get(
        "insights_dataset_id"
    ) != dataset_id:

        st.session_state[
            "insights_dataset_id"
        ] = dataset_id

        st.session_state[
            "insights_report"
        ] = None

        st.session_state[
            "insights_external_consent"
        ] = False

        st.session_state.pop(
            "insights_context",
            None
        )

    # --------------------------------------
    # Calculate Local Business Intelligence
    # --------------------------------------

    try:

        if "insights_context" not in st.session_state:

            st.session_state[
                "insights_context"
            ] = build_insights_context(df)

        context = st.session_state[
            "insights_context"
        ]

    except Exception:

        st.error(
            "Unable to calculate dataset insights "
            "from the current dataset."
        )

        return

    risks = context["detected_risks"]

    opportunities = context[
        "growth_opportunities"
    ]

    kpis = context[
        "dataset_summary"
    ].get("business_kpis", {})

    # --------------------------------------
    # Premium Header
    # --------------------------------------

    st.html("""
        <div class="insights-header">

            <div class="insights-eyebrow">
                Your strategic intelligence workspace
            </div>

            <div class="insights-title">
                ✦ AI Insights Studio
            </div>

            <div class="insights-subtitle">
                Discover what matters.
                Understand why.
                Decide what comes next.
                Transform calculated dataset intelligence
                into meaningful, actionable reports.
            </div>

        </div>
    """)

    # --------------------------------------
    # Supported Business Metrics
    # --------------------------------------

    # --------------------------------------
    # Overview Metrics
    # --------------------------------------

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Records Analyzed",
        f"{len(df):,}"
    )

    col2.metric(
        "Risk Indicators",
        f"{len(risks):02d}"
    )

    col3.metric(
        "Analytical Opportunities",
        f"{len(opportunities):02d}"
    )

    st.caption(
        "These indicators are calculated locally "
        "using Python. No AI API call is required."
    )

    st.divider()

    # --------------------------------------
    # Report Configuration
    # --------------------------------------

    st.html("""
        <div class="insights-section-title">
            Configure Your Intelligence Report
        </div>
    """)

    with st.container(border=True, key="insights_configuration"):

        report_type = st.selectbox(
            "Select report type",
            options=list(REPORT_TYPES.keys()),
            key="insights_report_type"
        )

        st.caption(
            REPORT_DESCRIPTIONS.get(
                report_type,
                ""
            )
        )

        # ----------------------------------
        # External Processing Consent
        # ----------------------------------

        with st.expander(
            "🔒 AI privacy and data processing",
            expanded=not st.session_state.get(
                "insights_external_consent",
                False
            )
        ):

            st.markdown(
                "InsightAI sends calculated dataset "
                "statistics, detected risks, potential "
                "opportunities and the selected report "
                "type to Groq for AI processing."
            )

            st.markdown(
                "Raw dataset rows are not intentionally "
                "sent by the report generator. "
                "However, aggregated statistics may "
                "still contain confidential dataset "
                "information."
            )

            st.markdown(
                "Only enable external processing if "
                "you have permission to share these "
                "dataset summaries."
            )

            consent = st.checkbox(
                "I agree to send calculated business "
                "summaries to Groq for report generation.",
                key="insights_external_consent"
            )

        # ----------------------------------
        # Generate Report
        # ----------------------------------

        if st.button(
            "✦ Generate Intelligence Report",
            type="primary",
            use_container_width=True,
            disabled=not consent,
            key="generate_insights_report"
        ):

            with st.spinner(
                "InsightAI is analyzing your dataset "
                "and preparing your intelligence report..."
            ):

                result = generate_business_report(
                    df=df,
                    report_type=report_type,
                    allow_external_processing=consent
                )

                st.session_state[
                    "insights_report"
                ] = result

        if not consent:

            st.caption(
                "Enable AI processing to generate "
                "your report. Local risk and opportunity "
                "analysis remains available."
            )

    st.divider()

    # --------------------------------------
    # Intelligence Workspace Tabs
    # --------------------------------------

    risk_tab, opportunity_tab, report_tab = st.tabs(
        [
            "🛡️ Risk Intelligence",
            "📈 Analytical Opportunities",
            "✦ AI Report"
        ]
    )

    with risk_tab:

        render_risk_cards(risks)

    with opportunity_tab:

        render_opportunity_cards(opportunities)

    with report_tab:

        result = st.session_state.get(
            "insights_report"
        )

        if (
            result
            and result.get("success")
            and result.get("report_type") != report_type
        ):

            st.info(
                "The displayed report was generated "
                "using a different report type. "
                "Generate a new report to update it."
            )

        render_generated_report(result)

    # --------------------------------------
    # Footer
    # --------------------------------------

    st.html("""
        <div class="insights-footer">
            ✦ InsightAI • Python Analytics × Generative AI
            • Evidence-based dataset intelligence
        </div>
    """)
