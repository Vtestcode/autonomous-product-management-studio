"""Streamlit UI for Autonomous Product Management Studio."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

import streamlit as st

from pm_copilot.config import DATA_DIR, OUTPUTS_DIR, get_model_name, get_temperature, validate_env
from pm_copilot.crew.orchestrator import run_product_cycle_from_inputs
from pm_copilot.utils.file_utils import (
    build_feedback_corpus,
    gather_feedback_text,
    load_metrics,
    parse_metrics_json,
    read_text_file,
)


st.set_page_config(
    page_title="Autonomous Product Management Studio",
    page_icon="P",
    layout="wide",
    initial_sidebar_state="collapsed",
)


SAMPLE_SCENARIOS = [
    {
        "name": "Onboarding and Notifications",
        "feedback_text": read_text_file(DATA_DIR / "sample_feedback.txt") if (DATA_DIR / "sample_feedback.txt").exists() else "",
        "csv_text": read_text_file(DATA_DIR / "sample_feedback.csv") if (DATA_DIR / "sample_feedback.csv").exists() else "",
        "metrics_text": json.dumps(load_metrics(), indent=2) if load_metrics() else "{}",
    },
    {
        "name": "Self-Serve Analytics Expansion",
        "feedback_text": """
Customer interview notes and support summaries:

1. Trial users say the first dashboard takes too long to build because they do not know which chart type to start with.
2. Customer success hears repeated complaints that stakeholders cannot understand metric definitions without asking the account team.
3. Several admins want a reusable executive summary view for weekly business reviews.
4. Analysts say exporting slides for leadership updates takes too much manual formatting every Friday.
5. Smaller teams asked for alert suggestions because they are unsure what thresholds matter.
6. A mid-market customer said scheduled email reports often reach the wrong stakeholders after org changes.
7. Power users want to save chart combinations as workspace templates.
8. Prospects asked whether dashboards can be shared externally with view-only permissions.
        """.strip(),
        "csv_text": """
source,segment,feedback,priority
interview,Mid-market,"We need a faster way to create an executive-ready dashboard without dragging every widget manually.",high
support_ticket,SMB,"Metric names are confusing and our team keeps asking what counts as an active account.",medium
nps_comment,Power user,"Saved dashboard templates would cut report setup time every week.",high
sales_call,Enterprise,"External sharing with view-only access would help us roll this out to clients.",medium
community_post,SMB,"Suggested alerts would help us know what to monitor first.",medium
        """.strip(),
        "metrics_text": json.dumps(
            {
                "week_start": "2026-03-16",
                "week_end": "2026-03-22",
                "active_users": 18420,
                "trial_to_paid_conversion_rate": 0.051,
                "dashboard_creation_completion_rate": 0.46,
                "scheduled_report_open_rate": 0.57,
                "weekly_export_count": 2460,
                "support_ticket_volume": 391,
                "top_support_categories": [
                    "dashboard setup friction",
                    "metric confusion",
                    "report formatting overhead",
                    "sharing permissions",
                ],
            },
            indent=2,
        ),
    },
    {
        "name": "Collaboration and Admin Controls",
        "feedback_text": """
Customer interview notes and support summaries:

1. Team leads say approval workflows are too rigid and force too many manual follow-ups in Slack.
2. New managers cannot quickly tell which requests are blocked, overdue, or waiting on another team.
3. Finance users asked for stronger audit history before approving larger budget changes.
4. Several customers want better @mention controls so updates reach only the right people.
5. Mobile reviewers said approving requests from their phone is possible but too slow when there are many line items.
6. One admin reported that permission setup is hard to reason about after reorganizations.
7. A customer asked for templated approval flows by department so they do not rebuild every process from scratch.
8. Support keeps hearing that notifications are useful for urgent work but overwhelming for low-risk approvals.
        """.strip(),
        "csv_text": """
source,segment,feedback,priority
support_ticket,Enterprise,"We need a clear audit trail for budget approvals or finance will not adopt this fully.",high
interview,Mid-market,"Managers need a better queue view that shows what is blocked and why.",high
nps_comment,SMB,"Notifications are too noisy for routine approvals but we still need urgent alerts fast.",medium
usability_test,Mobile,"Approving multi-line requests on mobile takes too many taps.",medium
sales_call,Enterprise,"Department-based workflow templates would accelerate rollout across business units.",medium
        """.strip(),
        "metrics_text": json.dumps(
            {
                "week_start": "2026-03-23",
                "week_end": "2026-03-29",
                "active_users": 9650,
                "approval_completion_rate": 0.68,
                "mobile_approval_completion_rate": 0.41,
                "notification_opt_out_rate": 0.27,
                "workflow_template_adoption_rate": 0.19,
                "support_ticket_volume": 244,
                "top_support_categories": [
                    "approval visibility",
                    "permission setup",
                    "audit requirements",
                    "notification overload",
                ],
            },
            indent=2,
        ),
    },
]


def apply_sample_scenario(index: int) -> None:
    scenario = SAMPLE_SCENARIOS[index % len(SAMPLE_SCENARIOS)]
    st.session_state["sample_index"] = index % len(SAMPLE_SCENARIOS)
    st.session_state["feedback_text"] = scenario["feedback_text"]
    st.session_state["csv_text"] = scenario["csv_text"]
    st.session_state["metrics_text"] = scenario["metrics_text"]


def initialize_form_state() -> None:
    if "sample_index" not in st.session_state:
        st.session_state["sample_index"] = 0
    if "use_sample" not in st.session_state:
        st.session_state["use_sample"] = True
    if "previous_use_sample" not in st.session_state:
        st.session_state["previous_use_sample"] = st.session_state["use_sample"]
    if "feedback_text" not in st.session_state or "csv_text" not in st.session_state or "metrics_text" not in st.session_state:
        apply_sample_scenario(st.session_state["sample_index"])


def decode_upload(uploaded_file) -> str:
    if not uploaded_file:
        return ""
    return uploaded_file.getvalue().decode("utf-8")


def load_recent_runs(limit: int = 6) -> List[Dict[str, object]]:
    summaries = sorted(OUTPUTS_DIR.glob("run_summary_*.json"), reverse=True)
    recent_runs: List[Dict[str, object]] = []
    for path in summaries[:limit]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["summary_path"] = str(path)
            recent_runs.append(payload)
        except json.JSONDecodeError:
            continue
    return recent_runs


def render_shell() -> None:
    st.markdown(
        """
        <style>
            :root {
                --bg: #eef3f9;
                --paper: #ffffff;
                --panel: rgba(255, 255, 255, 0.86);
                --ink: #142033;
                --muted: #5f6f86;
                --line: rgba(20, 32, 51, 0.10);
                --accent: #1d5fd2;
                --accent-2: #0f766e;
                --accent-3: #d9e7ff;
                --shadow: 0 22px 60px rgba(25, 55, 110, 0.12);
            }

            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(29, 95, 210, 0.10), transparent 24%),
                    radial-gradient(circle at top right, rgba(15, 118, 110, 0.08), transparent 20%),
                    linear-gradient(180deg, #f7faff 0%, #eef3f9 48%, #e7edf6 100%);
                color: var(--ink);
            }

            .block-container {
                max-width: 1440px;
                padding-top: 2rem;
                padding-bottom: 4rem;
            }

            h1, h2, h3, h4 {
                font-family: "Aptos Display", "Segoe UI Variable Display", "Trebuchet MS", sans-serif;
                letter-spacing: -0.02em;
                color: var(--ink);
            }

            p, li, label, .stMarkdown, .stTextInput, .stTextArea, .stSelectbox, .stSlider {
                font-family: "Aptos", "Segoe UI Variable Text", "Verdana", sans-serif;
            }

            .stMarkdown p,
            .stCaption,
            .stText,
            .stAlert {
                color: var(--ink);
            }

            .hero {
                padding: 2rem 2.2rem;
                border: 1px solid var(--line);
                border-radius: 28px;
                background:
                    linear-gradient(135deg, rgba(255,255,255,0.94), rgba(245,249,255,0.88)),
                    linear-gradient(160deg, rgba(217,231,255,0.55), rgba(226,244,242,0.35));
                box-shadow: var(--shadow);
                overflow: hidden;
                position: relative;
            }

            .hero:before {
                content: "";
                position: absolute;
                width: 420px;
                height: 420px;
                right: -130px;
                top: -160px;
                border-radius: 999px;
                background: rgba(29, 95, 210, 0.08);
            }

            .hero:after {
                content: "";
                position: absolute;
                width: 260px;
                height: 260px;
                right: 12%;
                bottom: -150px;
                border-radius: 999px;
                background: rgba(15, 118, 110, 0.08);
            }

            .hero-inner {
                position: relative;
                z-index: 1;
                display: grid;
                grid-template-columns: minmax(0, 1.45fr) minmax(300px, 0.8fr);
                gap: 2rem;
                align-items: stretch;
            }

            .hero-copy {
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                min-width: 0;
            }

            .hero-side {
                display: flex;
                flex-direction: column;
                gap: 1rem;
                min-width: 0;
            }

            .eyebrow {
                display: inline-block;
                font-size: 0.82rem;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: var(--accent);
                margin-bottom: 0.75rem;
                font-weight: 700;
            }

            .hero h1 {
                font-size: clamp(3rem, 6vw, 5.2rem);
                line-height: 0.92;
                margin: 0;
                max-width: 12ch;
            }

            .hero p {
                max-width: 44rem;
                color: var(--muted);
                font-size: 1.06rem;
                margin-top: 1rem;
                margin-bottom: 0;
            }

            .hero-panel {
                border-radius: 24px;
                padding: 1.15rem;
                background: rgba(247, 250, 255, 0.88);
                border: 1px solid rgba(20, 32, 51, 0.08);
                box-shadow: inset 0 1px 0 rgba(255,255,255,0.8);
            }

            .hero-panel h3 {
                margin: 0 0 0.6rem 0;
                font-size: 1.05rem;
            }

            .hero-list {
                margin: 0;
                padding-left: 1.1rem;
                color: var(--muted);
                line-height: 1.55;
            }

            .stat-strip {
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.9rem;
                margin-top: 0;
            }

            .stat-card {
                border-radius: 22px;
                padding: 1rem 1.1rem;
                background: rgba(255,255,255,0.82);
                border: 1px solid rgba(20,32,51,0.08);
                backdrop-filter: blur(8px);
            }

            .stat-card .label {
                color: var(--muted);
                font-size: 0.84rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                margin-bottom: 0.45rem;
            }

            .stat-card .value {
                font-size: 1.5rem;
                font-weight: 700;
                color: var(--ink);
            }

            .section-card {
                border: 1px solid var(--line);
                background: var(--panel);
                border-radius: 24px;
                padding: 1.2rem 1.2rem 0.9rem;
                box-shadow: var(--shadow);
                backdrop-filter: blur(10px);
            }

            .pill {
                display: inline-block;
                padding: 0.32rem 0.72rem;
                border-radius: 999px;
                font-size: 0.82rem;
                background: rgba(29, 95, 210, 0.08);
                border: 1px solid rgba(29, 95, 210, 0.14);
                color: #1f4ca3;
                margin-right: 0.45rem;
                margin-bottom: 0.45rem;
            }

            div[data-testid="stForm"],
            div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stTextArea"]),
            div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stFileUploader"]) {
                border-radius: 20px;
            }

            .artifact-banner {
                border-radius: 20px;
                padding: 0.95rem 1.05rem;
                margin-bottom: 0.8rem;
                background: linear-gradient(135deg, rgba(29, 95, 210, 0.08), rgba(15, 118, 110, 0.10));
                border: 1px solid rgba(29, 95, 210, 0.14);
            }

            .small-note {
                color: var(--muted);
                font-size: 0.92rem;
            }

            .instruction-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 0.9rem;
                margin-top: 1rem;
            }

            .instruction-card {
                border-radius: 22px;
                padding: 1rem 1rem 0.9rem;
                background: rgba(255, 255, 255, 0.8);
                border: 1px solid rgba(31, 27, 22, 0.1);
            }

            .instruction-card .step {
                font-size: 0.8rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: var(--accent);
                font-weight: 700;
            }

            .instruction-card .title {
                font-size: 1.02rem;
                font-weight: 700;
                color: var(--ink);
                margin: 0.35rem 0;
            }

            .instruction-card .body {
                font-size: 0.94rem;
                color: var(--muted);
                line-height: 1.45;
            }

            div[data-testid="stForm"] {
                background: rgba(255, 255, 255, 0.84);
                border: 1px solid var(--line);
                padding: 1.2rem;
                box-shadow: var(--shadow);
            }

            @media (max-width: 980px) {
                .hero-inner {
                    grid-template-columns: 1fr;
                }

                .hero h1 {
                    font-size: 2.4rem;
                    max-width: none;
                }

                .stat-strip {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }

                .instruction-grid {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }

            div[data-testid="stMarkdownContainer"] p,
            label,
            .stCheckbox label,
            .stToggle label,
            .stFileUploader label {
                color: #203047 !important;
            }

            label[data-testid="stWidgetLabel"] p,
            div[data-testid="stWidgetLabel"] p {
                color: #203047 !important;
                font-weight: 700 !important;
                font-size: 1rem !important;
            }

            div[data-baseweb="input"] input,
            div[data-baseweb="base-input"] input,
            div[data-baseweb="textarea"] textarea,
            textarea,
            input {
                color: #142033 !important;
                -webkit-text-fill-color: #142033 !important;
            }

            div[data-baseweb="input"],
            div[data-baseweb="base-input"],
            div[data-baseweb="textarea"] {
                background: rgba(250, 252, 255, 0.98) !important;
                border: 1px solid rgba(20, 32, 51, 0.14) !important;
                border-radius: 18px !important;
                box-shadow: none !important;
            }

            div[data-baseweb="textarea"] textarea,
            div[data-baseweb="input"] input,
            div[data-baseweb="base-input"] input {
                background: transparent !important;
                font-size: 1rem !important;
                line-height: 1.55 !important;
            }

            div[data-testid="stFileUploader"] section {
                background: rgba(250, 252, 255, 0.96);
                border: 1px dashed rgba(20, 32, 51, 0.16);
                border-radius: 18px;
            }

            div[data-testid="stFileUploader"] small,
            div[data-testid="stFileUploader"] span,
            div[data-testid="stFileUploader"] p,
            div[data-testid="stFileUploader"] div {
                color: #203047 !important;
            }

            div[data-testid="stFileUploader"] button {
                background: #1d5fd2 !important;
                color: #ffffff !important;
                border: 1px solid #1d5fd2 !important;
                border-radius: 14px !important;
                font-weight: 700 !important;
                box-shadow: none !important;
            }

            div[data-testid="stFileUploader"] button p,
            div[data-testid="stFileUploader"] button span {
                color: #ffffff !important;
            }

            div[data-testid="stFileUploaderDropzoneInstructions"] div,
            div[data-testid="stFileUploaderDropzoneInstructions"] span,
            div[data-testid="stFileUploaderDropzoneInstructions"] small,
            div[data-testid="stFileUploaderDropzone"] div,
            div[data-testid="stFileUploaderDropzone"] span,
            div[data-testid="stFileUploaderDropzone"] small {
                color: #64748b !important;
            }

            div[data-testid="stCheckbox"] label p,
            div[data-testid="stToggle"] label p {
                font-weight: 600 !important;
            }

            div[data-testid="stSliderTickBarMin"],
            div[data-testid="stSliderTickBarMax"],
            div[data-testid="stSliderThumbValue"] {
                color: var(--accent) !important;
            }

            div[data-testid="stButton"] button,
            div[data-testid="stFormSubmitButton"] button {
                background: linear-gradient(135deg, #1d5fd2, #194fb0) !important;
                color: #ffffff !important;
                border: none !important;
                border-radius: 999px !important;
                font-weight: 700 !important;
                min-height: 3rem !important;
                box-shadow: 0 10px 25px rgba(29, 95, 210, 0.22) !important;
            }

            div[data-testid="stButton"] button p,
            div[data-testid="stButton"] button span,
            div[data-testid="stFormSubmitButton"] button p,
            div[data-testid="stFormSubmitButton"] button span {
                color: #ffffff !important;
            }

            div[data-testid="stDownloadButton"] button {
                background: rgba(250, 252, 255, 0.96) !important;
                color: #203047 !important;
                border: 1px solid rgba(20, 32, 51, 0.14) !important;
                border-radius: 16px !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    st.markdown(
        """
        <section class="hero">
            <div class="hero-inner">
                <div class="hero-copy">
                    <div>
                        <div class="eyebrow">Autonomous Product Management Studio</div>
                        <h1>Turn raw feedback into clear product decisions.</h1>
                        <p>
                            Run the full PM workflow from one workspace: synthesize user pain, rank opportunities,
                            draft PRDs, and package the results into a leadership-ready weekly report.
                        </p>
                    </div>
                </div>
                <div class="hero-side">
                    <div class="hero-panel">
                        <h3>What You Get</h3>
                        <ul class="hero-list">
                            <li>Problem briefs from raw customer signals</li>
                            <li>Prioritized opportunities with scoring</li>
                            <li>Draft PRDs for the top bets</li>
                            <li>A weekly report ready to share</li>
                        </ul>
                    </div>
                    <div class="stat-strip">
                        <div class="stat-card">
                            <div class="label">Workflow</div>
                            <div class="value">4 Agents</div>
                        </div>
                        <div class="stat-card">
                            <div class="label">Artifacts</div>
                            <div class="value">4 Outputs</div>
                        </div>
                        <div class="stat-card">
                            <div class="label">Interface</div>
                            <div class="value">Streamlit</div>
                        </div>
                        <div class="stat-card">
                            <div class="label">Use Case</div>
                            <div class="value">PM Discovery</div>
                        </div>
                    </div>
                </div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_instructions() -> None:
    st.markdown(
        """
        <div class="instruction-grid">
            <div class="instruction-card">
                <div class="step">Step 1</div>
                <div class="title">Choose your data</div>
                <div class="body">Keep the bundled sample data for a demo, or replace it with your own notes, CSV feedback, and KPI JSON.</div>
            </div>
            <div class="instruction-card">
                <div class="step">Step 2</div>
                <div class="title">Set the run scope</div>
                <div class="body">Pick how many PRDs you want drafted and adjust the model settings only if you need a different tone or level of creativity.</div>
            </div>
            <div class="instruction-card">
                <div class="step">Step 3</div>
                <div class="title">Run the workflow</div>
                <div class="body">Set how many PRDs you want drafted, then click <strong>Run Studio Workflow</strong> to generate the full set of artifacts.</div>
            </div>
            <div class="instruction-card">
                <div class="step">Step 4</div>
                <div class="title">Review outputs</div>
                <div class="body">Read the generated markdown in the tabs below, download what you need, and revisit older runs in the archive tab.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sample_snapshot(metrics_text: str) -> None:
    try:
        metrics = parse_metrics_json(metrics_text)
    except json.JSONDecodeError:
        metrics = {}

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active Users", f"{metrics.get('active_users', 0):,}" if metrics else "N/A")
    conversion = metrics.get("trial_to_paid_conversion_rate")
    col2.metric("Trial to Paid", f"{conversion:.1%}" if isinstance(conversion, (int, float)) else "N/A")
    onboarding = metrics.get("onboarding_completion_rate")
    col3.metric("Onboarding Completion", f"{onboarding:.0%}" if isinstance(onboarding, (int, float)) else "N/A")
    notification = metrics.get("mobile_notification_delivery_within_1_minute")
    col4.metric("Notifications <1m", f"{notification:.0%}" if isinstance(notification, (int, float)) else "N/A")


def render_artifact_tabs(result: Dict[str, object]) -> None:
    artifact_contents = result.get("artifact_contents", {})
    prds = artifact_contents.get("prds", [])
    tabs = st.tabs(["Problem Briefs", "Prioritization", "PRDs", "Weekly Report"])

    with tabs[0]:
        st.markdown('<div class="artifact-banner"><strong>Research synthesis</strong><br/>Clusters customer pain into actionable themes and opportunities.</div>', unsafe_allow_html=True)
        st.markdown(artifact_contents.get("problem_briefs", "_No problem briefs generated._"))
        st.download_button(
            "Download Problem Briefs",
            artifact_contents.get("problem_briefs", ""),
            file_name="problem_briefs.md",
            use_container_width=True,
        )

    with tabs[1]:
        st.markdown('<div class="artifact-banner"><strong>Prioritized backlog</strong><br/>Applies a lightweight RICE lens to the discovered opportunities.</div>', unsafe_allow_html=True)
        st.markdown(artifact_contents.get("prioritized_opportunities", "_No prioritization output generated._"))
        st.download_button(
            "Download Prioritization",
            artifact_contents.get("prioritized_opportunities", ""),
            file_name="prioritized_opportunities.md",
            use_container_width=True,
        )

    with tabs[2]:
        if not prds:
            st.info("No PRDs were generated in this run.")
        else:
            prd_tabs = st.tabs([prd["title"] for prd in prds])
            for tab, prd in zip(prd_tabs, prds):
                with tab:
                    st.markdown(prd["content"])
                    st.download_button(
                        f"Download {prd['title']}",
                        prd["content"],
                        file_name=f"prd_{prd['rank']}.md",
                        use_container_width=True,
                        key=f"download-prd-{prd['rank']}",
                    )

    with tabs[3]:
        st.markdown('<div class="artifact-banner"><strong>Leadership-ready narrative</strong><br/>Summarizes the latest insights, priorities, and next steps.</div>', unsafe_allow_html=True)
        st.markdown(artifact_contents.get("weekly_report", "_No weekly report generated._"))
        st.download_button(
            "Download Weekly Report",
            artifact_contents.get("weekly_report", ""),
            file_name="weekly_report.md",
            use_container_width=True,
        )


def render_recent_runs() -> None:
    recent_runs = load_recent_runs()
    if not recent_runs:
        st.info("No saved runs yet. Generate a workflow to populate the archive.")
        return

    for run in recent_runs:
        with st.container():
            st.markdown('<div class="section-card">', unsafe_allow_html=True)
            top_titles = ", ".join(item["title"] for item in run.get("top_opportunities", [])) or "No opportunities parsed"
            st.subheader(Path(run["summary_path"]).name)
            st.caption(f"Summary file: {run['summary_path']}")
            st.write(f"Top opportunities: {top_titles}")
            st.json(run, expanded=False)
            st.markdown("</div>", unsafe_allow_html=True)


def main() -> None:
    initialize_form_state()
    render_shell()
    render_header()

    tab_studio, tab_archive, tab_about = st.tabs(["Studio", "Recent Runs", "How It Works"])

    with tab_studio:
        current_scenario = SAMPLE_SCENARIOS[st.session_state["sample_index"]]
        st.markdown(
            """
            <div class="section-card">
                <span class="pill">Research</span>
                <span class="pill">Prioritize</span>
                <span class="pill">PRD Drafting</span>
                <span class="pill">Weekly Reporting</span>
                <p class="small-note">
                    Bring your own feedback and metrics, or start with the bundled sample dataset.
                    The app writes generated artifacts into <code>pm_copilot/outputs</code>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_instructions()
        st.toggle("Prefill with rotating sample data", key="use_sample")
        if st.session_state.get("use_sample") and not st.session_state.get("previous_use_sample", False):
            apply_sample_scenario(st.session_state.get("sample_index", 0))
            st.session_state["previous_use_sample"] = True
            st.rerun()

        if not st.session_state.get("use_sample") and st.session_state.get("previous_use_sample", False):
            st.session_state["previous_use_sample"] = False

        if st.session_state.get("use_sample"):
            st.caption(f"Current rotating demo dataset: {current_scenario['name']}. A new sample will load after each successful run.")

        with st.form("pm-copilot-run-form"):
            left, right = st.columns([1.15, 0.85], gap="large")

            with left:
                st.subheader("Run Setup")
                st.caption("Paste raw customer notes or upload a feedback file. The CSV box is optional.")
                top_n = st.slider("Number of PRDs to draft", min_value=1, max_value=4, value=2)
                feedback_text = st.text_area(
                    "Interview Notes, Support Summaries, or Raw Feedback",
                    key="feedback_text",
                    height=260,
                    placeholder="Paste qualitative feedback here...",
                )
                csv_text = st.text_area(
                    "Optional CSV Feedback",
                    key="csv_text",
                    height=180,
                    placeholder="source,segment,feedback,priority",
                )
                uploaded_feedback = st.file_uploader(
                    "Upload a .txt or .csv file to append",
                    type=["txt", "csv"],
                    accept_multiple_files=True,
                )

            with right:
                st.subheader("Runtime")
                st.caption("Set the model inputs and KPI snapshot used to shape the report.")
                model_name = st.text_input("Model", value=get_model_name())
                temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=float(get_temperature()), step=0.1)
                verbose = st.checkbox("Verbose CrewAI logs", value=os.getenv("PM_VERBOSE", "false").lower() == "true")
                metrics_text = st.text_area(
                    "Metrics JSON",
                    key="metrics_text",
                    height=230,
                    placeholder='{"active_users": 12480}',
                )
                uploaded_metrics = st.file_uploader("Upload metrics JSON", type=["json"], accept_multiple_files=False)

            submitted = st.form_submit_button("Run Studio Workflow", use_container_width=True)

        st.subheader("Metrics Snapshot")
        st.caption("Quick preview of the KPI JSON currently loaded into the workflow.")
        render_sample_snapshot(metrics_text)

        if submitted:
            merged_feedback_text = feedback_text.strip()
            merged_csv_text = csv_text.strip()

            for uploaded in uploaded_feedback or []:
                uploaded_text = decode_upload(uploaded)
                if uploaded.name.lower().endswith(".csv"):
                    merged_csv_text = "\n".join(part for part in [merged_csv_text, uploaded_text] if part.strip())
                else:
                    merged_feedback_text = "\n\n".join(part for part in [merged_feedback_text, uploaded_text] if part.strip())

            if uploaded_metrics:
                metrics_text = decode_upload(uploaded_metrics)

            os.environ["OPENAI_MODEL"] = model_name.strip()
            os.environ["OPENAI_TEMPERATURE"] = str(temperature)
            os.environ["PM_VERBOSE"] = str(verbose).lower()

            try:
                validate_env()
                feedback_corpus = build_feedback_corpus(
                    text_feedback=merged_feedback_text,
                    csv_feedback=merged_csv_text,
                )
                metrics_payload = parse_metrics_json(metrics_text)
            except Exception as exc:
                st.error(str(exc))
            else:
                with st.spinner("Running the research, prioritization, PRD drafting, and reporting workflow..."):
                    result = run_product_cycle_from_inputs(
                        feedback_corpus=feedback_corpus,
                        metrics_snapshot=metrics_payload,
                        top_n=top_n,
                        feedback_source="Streamlit studio input",
                        metrics_source="Streamlit studio input",
                    )
                st.session_state["latest_result"] = result
                if st.session_state.get("use_sample"):
                    apply_sample_scenario(st.session_state["sample_index"] + 1)
                st.session_state["flash_message"] = "Artifacts generated successfully."
                st.rerun()

        latest_result = st.session_state.get("latest_result")
        if st.session_state.get("flash_message"):
            st.success(st.session_state.pop("flash_message"))
        if latest_result:
            st.subheader("Generated Artifacts")
            st.caption("Each tab shows the full markdown artifact and lets you download it directly.")
            render_artifact_tabs(latest_result)
            with st.expander("Run Summary", expanded=False):
                st.json(latest_result, expanded=False)

    with tab_archive:
        render_recent_runs()

    with tab_about:
        st.markdown(
            """
            ### What this UI wraps

            This interface sits on top of the existing CrewAI workflow and helps you run it without the CLI.

            1. The research agent clusters messy feedback into a set of PM-ready problem briefs.
            2. The prioritization agent ranks the opportunities with a lightweight RICE-style frame.
            3. The PRD agent drafts implementation-ready product requirement documents for the top bets.
            4. The reporting agent packages the run into a concise weekly report.

            The generated markdown files are still saved to `pm_copilot/outputs`, so the studio works as a friendlier layer over the same underlying workflow.
            """
        )
        st.code("streamlit run streamlit_app.py", language="bash")
        st.caption(f"Artifacts directory: {OUTPUTS_DIR}")
        st.caption(f"Bundled sample feedback corpus preview: {gather_feedback_text()[:220]}...")


if __name__ == "__main__":
    main()
