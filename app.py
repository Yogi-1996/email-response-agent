import sys
import os
import streamlit as st
from pathlib import Path

# ── Allow imports from project root ─────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import process_folder
from models.workflow import WorkflowState

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Email Agent",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}

/* Dark background */
.stApp {
    background-color: #0e1117;
    color: #e2e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #161b27;
    border-right: 1px solid #2d3748;
}

/* Email card in sidebar */
.email-card {
    padding: 10px 12px;
    border-radius: 6px;
    margin-bottom: 8px;
    cursor: pointer;
    border-left: 3px solid transparent;
    background: #1e2535;
    transition: all 0.15s ease;
}
.email-card:hover { background: #252d40; }
.email-card.selected { border-left-color: #63b3ed; background: #1a2540; }

/* Priority badges */
.badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 9999px;
    font-size: 11px;
    font-weight: 600;
    font-family: 'IBM Plex Mono', monospace;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.badge-critical { background: #7f1d1d; color: #fca5a5; }
.badge-high     { background: #78350f; color: #fcd34d; }
.badge-medium   { background: #1e3a5f; color: #93c5fd; }
.badge-low      { background: #1a2e1a; color: #86efac; }
.badge-blocked  { background: #2d1b4e; color: #c4b5fd; }

/* Queue status badges */
.badge-waiting  { background: #78350f; color: #fcd34d; }
.badge-queued   { background: #14532d; color: #86efac; }

/* Sentiment badges */
.badge-neutral  { background: #1e293b; color: #94a3b8; }
.badge-positive { background: #14532d; color: #86efac; }
.badge-negative { background: #7f1d1d; color: #fca5a5; }

/* Metric tiles */
.metric-tile {
    background: #1e2535;
    border: 1px solid #2d3748;
    border-radius: 8px;
    padding: 14px 18px;
    text-align: center;
}
.metric-tile .val {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 24px;
    font-weight: 600;
    color: #63b3ed;
}
.metric-tile .lbl {
    font-size: 11px;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 2px;
}

/* Section headers */
.section-header {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #4a5568;
    border-bottom: 1px solid #2d3748;
    padding-bottom: 6px;
    margin: 20px 0 12px 0;
}

/* Email body box */
.email-body {
    background: #161b27;
    border: 1px solid #2d3748;
    border-radius: 6px;
    padding: 16px 20px;
    font-family: 'IBM Plex Sans', sans-serif;
    font-size: 14px;
    line-height: 1.7;
    color: #cbd5e0;
    white-space: pre-wrap;
}

/* Draft reply box */
.draft-body {
    background: #0d1f12;
    border: 1px solid #276749;
    border-radius: 6px;
    padding: 16px 20px;
    font-size: 14px;
    line-height: 1.7;
    color: #c6f6d5;
    white-space: pre-wrap;
}

/* Info row */
.info-row {
    display: flex;
    justify-content: space-between;
    padding: 7px 0;
    border-bottom: 1px solid #1e2535;
    font-size: 13px;
}
.info-row .key { color: #718096; }
.info-row .val { color: #e2e8f0; font-family: 'IBM Plex Mono', monospace; font-size: 12px; }

/* Progress bar override */
.stProgress > div > div { background-color: #63b3ed !important; }

/* Tab styling */
.stTabs [data-baseweb="tab"] {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 12px;
    letter-spacing: 0.06em;
}

/* Hide streamlit branding */
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────────────────

PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "unknown": 4}

def priority_badge(priority: str) -> str:
    p = priority.lower()
    cls = f"badge-{p}" if p in ("critical", "high", "medium", "low") else "badge-low"
    return f'<span class="badge {cls}">{priority}</span>'

def queue_badge(status: str) -> str:
    cls = "badge-queued" if status == "queued" else ("badge-blocked" if status == "blocked" else "badge-waiting")
    return f'<span class="badge {cls}">{status}</span>'

def sentiment_badge(sentiment: str) -> str:
    s = sentiment.lower()
    cls = f"badge-{s}" if s in ("positive", "negative", "neutral") else "badge-neutral"
    return f'<span class="badge {cls}">{sentiment}</span>'

def score_bar(label: str, value: float, color: str = "#63b3ed"):
    pct = int(value * 100)
    st.markdown(f"""
    <div style="margin-bottom:10px">
        <div style="display:flex;justify-content:space-between;margin-bottom:4px">
            <span style="font-size:12px;color:#718096">{label}</span>
            <span style="font-size:12px;font-family:'IBM Plex Mono',monospace;color:{color}">{pct}%</span>
        </div>
        <div style="background:#1e2535;border-radius:4px;height:6px">
            <div style="background:{color};width:{pct}%;height:6px;border-radius:4px"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def info_row(key: str, val: str):
    st.markdown(f"""
    <div class="info-row">
        <span class="key">{key}</span>
        <span class="val">{val}</span>
    </div>
    """, unsafe_allow_html=True)


# ── Session state ─────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = []
if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = 0


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 4px 0 20px 0">
        <div style="font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:600;color:#e2e8f0;letter-spacing:0.04em">
            ✉ EMAIL AGENT
        </div>
        <div style="font-size:11px;color:#4a5568;margin-top:2px;letter-spacing:0.08em">
            AGENTIC RESPONSE SYSTEM
        </div>
    </div>
    """, unsafe_allow_html=True)

    folder_path = st.text_input(
        "Folder path",
        placeholder=r"D:\emails\inbox",
        label_visibility="collapsed",
    )

    run_clicked = st.button("▶  Run Agent", use_container_width=True, type="primary")

    if run_clicked:
        if not folder_path.strip():
            st.error("Enter a folder path first.")
        elif not Path(folder_path).exists():
            st.error("Folder not found.")
        else:
            with st.spinner("Processing emails…"):
                try:
                    results = process_folder(folder_path.strip())
                    # Sort by priority
                    results.sort(
                        key=lambda w: PRIORITY_ORDER.get(
                            w.classification.priority_label.lower() if w.classification else "unknown", 4
                        )
                    )
                    st.session_state.results = results
                    st.session_state.selected_idx = 0
                    st.success(f"Processed {len(results)} email(s)")
                except Exception as e:
                    st.error(f"Error: {e}")

    # ── Email list ────────────────────────────────────────────────────────────
    if st.session_state.results:
        st.markdown('<div class="section-header">INBOX</div>', unsafe_allow_html=True)

        for i, w in enumerate(st.session_state.results):
            priority = w.classification.priority_label if w.classification else "unknown"
            subject  = w.email.subject or "(no subject)"
            sender   = w.email.sender or ""
            short_sub = subject[:34] + "…" if len(subject) > 36 else subject
            selected_cls = "selected" if i == st.session_state.selected_idx else ""

            clicked = st.button(
                f"{short_sub}",
                key=f"email_btn_{i}",
                use_container_width=True,
                help=f"{sender} — {priority}",
            )
            if clicked:
                st.session_state.selected_idx = i

            col1, col2 = st.columns([3, 2])
            with col1:
                st.markdown(f"<span style='font-size:11px;color:#4a5568'>{sender[:28]}</span>", unsafe_allow_html=True)
            with col2:
                st.markdown(priority_badge(priority), unsafe_allow_html=True)
            st.markdown("<div style='margin-bottom:4px'></div>", unsafe_allow_html=True)


# ── Main area ─────────────────────────────────────────────────────────────────
if not st.session_state.results:
    # Empty state
    st.markdown("""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:70vh;gap:12px">
        <div style="font-size:48px">✉️</div>
        <div style="font-family:'IBM Plex Mono',monospace;font-size:20px;color:#4a5568;letter-spacing:0.06em">
            NO EMAILS LOADED
        </div>
        <div style="font-size:14px;color:#2d3748;text-align:center;max-width:360px">
            Enter a folder path in the sidebar and click Run Agent to process emails.
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()


# ── Selected workflow ─────────────────────────────────────────────────────────
w: WorkflowState = st.session_state.results[st.session_state.selected_idx]
email = w.email
clf   = w.classification
ctx   = w.context
draft = w.draft
sched = w.schedule

# ── Top header ────────────────────────────────────────────────────────────────
col_title, col_badges = st.columns([3, 2])
with col_title:
    st.markdown(f"""
    <div style="font-size:20px;font-weight:600;color:#e2e8f0;margin-bottom:4px">{email.subject}</div>
    <div style="font-size:13px;color:#718096">{email.sender} &nbsp;·&nbsp; {email.timestamp.strftime('%d %b %Y, %H:%M') if email.timestamp else '—'}</div>
    """, unsafe_allow_html=True)
with col_badges:
    if clf:
        st.markdown(
            f"<div style='text-align:right;padding-top:6px'>"
            f"{priority_badge(clf.priority_label)} &nbsp;"
            f"{sentiment_badge(clf.sentiment)} &nbsp;"
            f"{'<span class=\"badge badge-high\">⚠ ESCALATE</span>' if clf.escalation_required else ''}"
            f"</div>",
            unsafe_allow_html=True
        )

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

# ── Summary metrics ───────────────────────────────────────────────────────────
m1, m2, m3, m4, m5 = st.columns(5)
tiles = [
    (m1, f"{clf.urgency}/10" if clf else "—",        "URGENCY"),
    (m2, f"{clf.confidence_score:.0%}" if clf else "—", "CONFIDENCE"),
    (m3, f"{draft.confidence_score:.0%}" if draft else "—", "DRAFT CONF"),
    (m4, sched.queue_status.upper() if sched else "—",  "QUEUE"),
    (m5, sched.send_time.strftime("%H:%M") if sched else "—", "SEND TIME"),
]
for col, val, lbl in tiles:
    with col:
        st.markdown(f"""
        <div class="metric-tile">
            <div class="val">{val}</div>
            <div class="lbl">{lbl}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_email, tab_classify, tab_draft, tab_schedule, tab_context = st.tabs([
    "📧  Email", "🏷  Classification", "✍  Draft", "🕐  Schedule", "🗂  Context"
])


# ── Tab 1: Email ──────────────────────────────────────────────────────────────
with tab_email:
    st.markdown('<div class="section-header">HEADERS</div>', unsafe_allow_html=True)
    info_row("From",      str(email.sender))
    info_row("To",        ", ".join(str(r) for r in email.recipients))
    info_row("Subject",   email.subject)
    info_row("Date",      str(email.timestamp))
    info_row("Thread-ID", email.thread_id)
    info_row("Source",    email.source_type)
    if email.attachments:
        info_row("Attachments", str(len(email.attachments)))

    st.markdown('<div class="section-header">BODY</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="email-body">{email.body}</div>', unsafe_allow_html=True)


# ── Tab 2: Classification ─────────────────────────────────────────────────────
with tab_classify:
    if not clf:
        st.info("Classification not available.")
    else:
        col_l, col_r = st.columns(2)

        with col_l:
            st.markdown('<div class="section-header">CLASSIFICATION</div>', unsafe_allow_html=True)
            info_row("Category",   clf.category)
            info_row("Intent",     clf.intent)
            info_row("Language",   clf.language)
            info_row("Priority",   clf.priority_label)
            info_row("Sentiment",  clf.sentiment)
            info_row("Escalation", "Yes ⚠" if clf.escalation_required else "No")

        with col_r:
            st.markdown('<div class="section-header">SCORES</div>', unsafe_allow_html=True)
            score_bar("Confidence",       clf.confidence_score, "#63b3ed")
            score_bar("Urgency",          clf.urgency / 10,     "#f6ad55")
            score_bar("Spam Probability", clf.spam_probability, "#fc8181")

        if clf.notes:
            st.markdown('<div class="section-header">REASONING</div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div style="background:#161b27;border:1px solid #2d3748;border-radius:6px;
                        padding:14px 18px;font-size:13px;color:#a0aec0;line-height:1.65">
                {clf.notes}
            </div>
            """, unsafe_allow_html=True)


# ── Tab 3: Draft ──────────────────────────────────────────────────────────────
with tab_draft:
    if not draft:
        st.info("Draft not available.")
    else:
        col_l, col_r = st.columns([3, 1])

        with col_r:
            st.markdown('<div class="section-header">METADATA</div>', unsafe_allow_html=True)
            info_row("Model",       draft.generated_by)
            info_row("Tone",        draft.tone)
            info_row("Status",      draft.approval_status)
            info_row("Personalized", "Yes" if draft.personalization_applied else "No")
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            score_bar("Draft Confidence",   draft.confidence_score,       "#68d391")
            score_bar("Hallucination Risk", draft.hallucination_risk_score, "#fc8181")

        with col_l:
            st.markdown('<div class="section-header">GENERATED REPLY</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="draft-body">{draft.generated_reply}</div>', unsafe_allow_html=True)

            if draft.reviewer_notes:
                st.warning(f"Reviewer notes: {draft.reviewer_notes}")


# ── Tab 4: Schedule ───────────────────────────────────────────────────────────
with tab_schedule:
    if not sched:
        st.info("Schedule not available.")
    else:
        col_l, col_r = st.columns(2)

        with col_l:
            st.markdown('<div class="section-header">SCHEDULE DETAILS</div>', unsafe_allow_html=True)
            info_row("Priority",          sched.priority.upper())
            info_row("Queue Status",      sched.queue_status)
            info_row("Scheduled At",      sched.scheduled_at.strftime("%Y-%m-%d %H:%M:%S UTC"))
            info_row("Send Time",         sched.send_time.strftime("%Y-%m-%d %H:%M:%S UTC"))
            info_row("Channel",           sched.dispatch_channel)
            info_row("Retry Count",       str(sched.retry_count))
            info_row("Requires Approval", "Yes" if sched.requires_human_approval else "No (auto-queued)")

        with col_r:
            st.markdown('<div class="section-header">SEND WINDOW</div>', unsafe_allow_html=True)
            delta = sched.send_time - sched.scheduled_at
            total_mins = int(delta.total_seconds() / 60)
            if total_mins < 60:
                window_str = f"{total_mins} min"
            else:
                window_str = f"{total_mins // 60}h {total_mins % 60}m"

            color = {"queued": "#68d391", "waiting_approval": "#f6ad55", "blocked": "#fc8181"}.get(sched.queue_status, "#63b3ed")
            st.markdown(f"""
            <div style="background:#1e2535;border:1px solid #2d3748;border-radius:8px;
                        padding:28px;text-align:center;margin-top:8px">
                <div style="font-family:'IBM Plex Mono',monospace;font-size:36px;
                            font-weight:600;color:{color}">{window_str}</div>
                <div style="font-size:11px;color:#4a5568;text-transform:uppercase;
                            letter-spacing:0.1em;margin-top:6px">until dispatch</div>
                <div style="margin-top:16px">{queue_badge(sched.queue_status)}</div>
            </div>
            """, unsafe_allow_html=True)

        if sched.reviewer_notes:
            st.markdown('<div class="section-header">REVIEWER NOTES</div>', unsafe_allow_html=True)
            st.warning(sched.reviewer_notes)


# ── Tab 5: Context ────────────────────────────────────────────────────────────
with tab_context:
    if not ctx:
        st.info("Context not available.")
    else:
        col_l, col_r = st.columns([1, 2])

        with col_l:
            st.markdown('<div class="section-header">CUSTOMER</div>', unsafe_allow_html=True)
            meta = ctx.customer_metadata
            info_row("ID",     meta.customer_id)
            info_row("Name",   meta.customer_name)
            info_row("Tier",   meta.tier)
            info_row("Region", meta.region)

            if ctx.sentiment_history:
                st.markdown('<div class="section-header">SENTIMENT HISTORY</div>', unsafe_allow_html=True)
                for s in ctx.sentiment_history:
                    st.markdown(f"&nbsp; {sentiment_badge(s)}", unsafe_allow_html=True)

        with col_r:
            st.markdown(
                f'<div class="section-header">HISTORICAL INTERACTIONS &nbsp;'
                f'<span style="color:#63b3ed">{len(ctx.historical_interactions)}</span></div>',
                unsafe_allow_html=True
            )
            if ctx.historical_interactions:
                for i, doc in enumerate(ctx.historical_interactions, 1):
                    with st.expander(f"Interaction #{i}", expanded=(i == 1)):
                        st.markdown(f"""
                        <div style="font-size:13px;color:#a0aec0;line-height:1.65;
                                    white-space:pre-wrap;font-family:'IBM Plex Sans',sans-serif">
{doc}
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background:#161b27;border:1px dashed #2d3748;border-radius:6px;
                            padding:24px;text-align:center;color:#4a5568;font-size:13px">
                    No historical interactions found for this sender.
                </div>
                """, unsafe_allow_html=True)