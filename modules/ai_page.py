
import os
import hashlib
from textwrap import dedent

import streamlit as st

from modules.ai_engine import generate_ai_response


# ==========================================
# AI ASSISTANT STYLING
# ==========================================

def apply_ai_styles():

    st.html("""
    <style>
    .stApp .ai-header {
        background: linear-gradient(115deg,#3B1D75,#6D28D9,#4F46E5) !important;
        border: 1px solid #A78BFA;
        border-radius: 24px;
        padding: 28px 32px;
        margin-bottom: 18px;
        box-shadow: 0 12px 32px rgba(76,29,149,.15);
    }
    .stApp .ai-eyebrow {color:#DDD6FE !important;font-size:11px;font-weight:750;letter-spacing:2px;text-transform:uppercase;}
    .stApp .ai-title {color:#FFFFFF !important;font-family:Outfit,sans-serif;font-size:clamp(27px,4vw,38px);font-weight:750;letter-spacing:-1px;margin:8px 0;}
    .stApp .ai-subtitle {color:#E0E7FF !important;font-size:14px;line-height:1.8;max-width:740px;}
    .stApp .ai-dataset {background:linear-gradient(120deg,#EDE9FE,#E0E7FF) !important;border:1px solid #C4B5FD;border-radius:16px;padding:16px 20px;margin-bottom:12px;}
    .stApp .ai-dataset-label {color:#6D28D9 !important;font-size:10px;font-weight:800;letter-spacing:1.8px;}
    .stApp .ai-dataset-name {color:#312E81 !important;font-size:18px;font-weight:700;margin-top:5px;}
    .stApp .ai-dataset-info {color:#514278 !important;font-size:13px;margin-top:4px;}
    .stApp .ai-welcome {text-align:center;padding:24px 20px;background:linear-gradient(145deg,#EDE9FE,#E0E7FF);border:1px solid #D8CCF4;border-radius:22px;margin-bottom:12px;}
    .stApp .ai-welcome-icon {font-size:36px;color:#7C3AED !important;margin-bottom:8px;}
    .stApp .ai-welcome-title {color:#312E81 !important;font-family:Outfit,sans-serif;font-size:clamp(24px,3vw,30px);font-weight:750;}
    .stApp .ai-welcome-accent {color:#6D28D9 !important;font-size:22px;font-weight:650;margin-top:5px;}
    .stApp .ai-welcome-description {color:#514278 !important;font-size:14px;line-height:1.8;max-width:550px;margin:12px auto;}
    .stApp [data-testid="stChatMessage"] {background:linear-gradient(145deg,#F0EAFF,#E0E7FF) !important;border:1px solid #D8CCF4 !important;border-radius:18px;padding:18px;margin-bottom:10px;box-shadow:0 5px 18px rgba(76,29,149,.06);}
    .stApp [data-testid="stChatMessage"] :is(p,li,td,th) {color:#312E81 !important;font-size:15px;line-height:1.8;}
    .stApp [data-testid="stChatMessage"] :is(h1,h2,h3,h4,strong) {color:#5B21B6 !important;}
    .stApp [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background:linear-gradient(120deg,#5B21B6,#4338CA) !important;border-color:#6D28D9 !important;}
    .stApp [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) :is(p,li,strong,h1,h2,h3,h4,a) {color:#FFFFFF !important;}
    .stApp [data-testid="stChatInput"] {background:#EDE9FE !important;border:1px solid #C4B5FD;border-radius:16px;}
    .stApp [data-testid="stChatInput"] textarea {color:#312E81 !important;font-size:15px;font-weight:550;}
    .stApp [data-testid="stChatInput"] textarea::placeholder {color:#65558A;}
    .stApp [class*="st-key-ai_suggestion_"] button {background:linear-gradient(120deg,#EDE9FE,#E0E7FF) !important;border:1px solid #C4B5FD !important;border-radius:14px;min-height:48px;box-shadow:none !important;}
    .stApp [class*="st-key-ai_suggestion_"] button p {color:#5B21B6 !important;font-weight:650;}
    .stApp [class*="st-key-ai_suggestion_"] button:disabled {opacity:.55;}
    .stApp [class*="st-key-ai_suggestion_"] button:not(:disabled):hover {border-color:#7C3AED !important;background:#DDD6FE !important;}
    @media(max-width:640px) {.stApp .ai-header {padding:20px;} .stApp .ai-welcome {padding:18px 12px;}}
    </style>
    """)


# ==========================================
# SUGGESTED QUESTIONS
# ==========================================

SUGGESTED_QUESTIONS = {
    "📊 Dataset Overview": "Summarize the dataset structure and key calculated statistics.",
    "🛡️ Data Quality": "Explain missing values, duplicates and limitations in the supplied profile.",
    "🔍 Patterns & Relationships": "Describe the strongest available correlations and their limitations.",
    "📈 Next Steps": "Suggest useful follow-up analyses appropriate to this dataset, without inventing results."
}


# ==========================================
# DATASET IDENTITY
# ==========================================

def get_dataset_identity(df):

    dataset_bytes = df.to_csv(
        index=False
    ).encode("utf-8")

    return hashlib.sha256(
        dataset_bytes
    ).hexdigest()


# ==========================================
# CONVERSATION EXPORT
# ==========================================

def export_conversation(messages):

    content = [
        "# InsightAI — AI Conversation",
        "",
        "AI-generated analysis may contain inaccuracies.",
        ""
    ]

    for message in messages:

        role = (
            "You"
            if message["role"] == "user"
            else "InsightAI Assistant"
        )

        content.append(f"## {role}")
        content.append("")
        content.append(message["content"])
        content.append("")
        content.append("---")
        content.append("")

    return "\n".join(content)


# ==========================================
# MAIN AI ASSISTANT PAGE
# ==========================================

def render_ai_page(df):

    apply_ai_styles()

    if df is None or df.empty:

        st.warning(
            "Please upload a valid dataset to use "
            "the AI Assistant."
        )

        return

    # --------------------------------------
    # Session State
    # --------------------------------------

    dataset_id = get_dataset_identity(df)

    if st.session_state.get(
        "ai_dataset_id"
    ) != dataset_id:

        st.session_state["ai_dataset_id"] = dataset_id
        st.session_state["ai_messages"] = []
        st.session_state["ai_external_consent"] = False

    if "ai_messages" not in st.session_state:

        st.session_state["ai_messages"] = []

    messages = st.session_state["ai_messages"]

    # --------------------------------------
    # Header
    # --------------------------------------

    st.html("""
        <div class="ai-header">

            <div class="ai-eyebrow">
                Your intelligent analytics workspace
            </div>

            <div class="ai-title">
                ✦ InsightAI Assistant
            </div>

            <div class="ai-subtitle">
                Intelligence beyond numbers.
                Transform your uploaded data into
                meaningful conversations and actionable
                insights.
            </div>

        </div>
    """)

    # --------------------------------------
    # Dataset Information
    # --------------------------------------

    st.html(f"""
        <div class="ai-dataset">

            <div class="ai-dataset-label">
                ACTIVE DATASET
            </div>

            <div class="ai-dataset-name">
                Connected Dataset
            </div>

            <div class="ai-dataset-info">
                {len(df):,} records
                &nbsp; • &nbsp;
                {len(df.columns)} columns
                &nbsp; • &nbsp;
                Context-aware analysis
            </div>

        </div>
    """)

    # --------------------------------------
    # Privacy and Consent
    # --------------------------------------

    with st.expander(
        "🔒 AI privacy and data processing",
        expanded=not st.session_state.get(
            "ai_external_consent", False
        )
    ):

        st.markdown(dedent("""
            InsightAI uses Groq Cloud to generate AI responses.

            Information sent to Groq includes:

            - Your current question.
            - Calculated dataset summaries, including column names, data types, aggregate statistics and supported retail group labels.
            - A limited amount of recent conversation history.

            Raw dataset rows are not intentionally sent by
            the AI engine. Aggregates and column names may still reveal sensitive information. Do not enable AI processing for confidential or sensitive datasets unless you have permission.

            Avoid entering passwords, personal information,
            confidential business information or other
            sensitive details in your questions.

            AI responses may contain inaccuracies.
            Always verify important findings using the
            Analytics and SQL sections.
        """).strip())

        consent = st.checkbox(
            "I agree to send my questions, calculated "
            "dataset summaries and recent conversation "
            "history to Groq for AI processing.",
            key="ai_external_consent"
        )

    # --------------------------------------
    # Conversation Controls
    # --------------------------------------

    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:

        if consent:

            st.success("✦ AI Assistant enabled")

        else:

            st.info("Enable AI processing to begin")

    with col2:

        if st.button(
            "Clear Chat",
            key="clear_ai_chat",
            use_container_width=True,
            disabled=not messages
        ):

            st.session_state["ai_messages"] = []

            st.rerun()

    with col3:

        st.download_button(
            label="Download Chat",
            data=export_conversation(messages),
            file_name="insightai_conversation.md",
            mime="text/markdown",
            use_container_width=True,
            disabled=not messages
        )

    st.divider()

    # --------------------------------------
    # Welcome Screen
    # --------------------------------------

    selected_question = None

    if not messages:

        st.html("""
            <div class="ai-welcome">

                <div class="ai-welcome-icon">
                    ✦
                </div>

                <div class="ai-welcome-title">
                    Your data has a story.
                </div>

                <div class="ai-welcome-accent">
                    Let's uncover it.
                </div>

                <div class="ai-welcome-description">
                    Ask questions about your dataset,
                    explore important patterns and discover
                    opportunities hidden within your data.
                </div>

            </div>
        """)

        st.markdown("#### Suggested questions")

        columns = st.columns(2)

        for index, (label, question) in enumerate(
            SUGGESTED_QUESTIONS.items()
        ):

            with columns[index % 2]:

                if st.button(
                    label,
                    key=f"ai_suggestion_{index}",
                    use_container_width=True,
                    disabled=not consent
                ):

                    selected_question = question

    # --------------------------------------
    # Previous Conversation
    # --------------------------------------

    for message in messages:

        avatar = (
            None
            if message["role"] == "user"
            else "✨"
        )

        with st.chat_message(
            message["role"],
            avatar=avatar
        ):

            st.markdown(message["content"])

    # --------------------------------------
    # Chat Input
    # --------------------------------------

    typed_question = st.chat_input(
        "Ask a question about your dataset...",
        disabled=not consent,
        max_chars=1500,
        key="insightai_chat_input"
    )

    question = selected_question or typed_question

    # --------------------------------------
    # Generate AI Response
    # --------------------------------------

    if question and consent:

        question = question.strip()

        if not question:

            return

        previous_history = messages.copy()

        messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message(
            "user",
            avatar=None
        ):

            st.markdown(question)

        with st.chat_message(
            "assistant",
            avatar="✨"
        ):

            with st.spinner(
                "InsightAI is analyzing your data..."
            ):

                answer = generate_ai_response(
                    question=question,
                    df=df,
                    chat_history=previous_history,
                    allow_external_processing=consent
                )

            st.markdown(answer)

        messages.append({
            "role": "assistant",
            "content": answer
        })

        st.session_state["ai_messages"] = messages

        st.rerun()

    # --------------------------------------
    # Footer
    # --------------------------------------

    model_name = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    )

    st.caption(
        f"✦ Powered by Groq • {model_name} • "
        "Data-grounded AI • Verify important insights"
    )
