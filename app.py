"""Smart Campus Hub — Pure Python & Streamlit Modular Application.

Authenticated via SQLite + SHA-256 (`campus_hub.db`), strictly zero mock data
on initialization, with per-user persistent storage and a dark-mode SaaS UI.
"""

from __future__ import annotations

from typing import Callable

import streamlit as st

from core.ai_engine import probe_ollama
from core.database import init_db
from core.state_manager import (
    compute_overall_readiness,
    export_state_json,
    import_state_json,
    init_session_state,
    logout_user,
    reset_all_state,
)
from core.ui_theme import apply_dark_saas_theme
from modules import (
    ambient_iot_sensors,
    analytics_reports,
    attendance_simulator,
    auth_ui,
    career_roadmap,
    daily_study_planner,
    focus_timer,
    light_sound_optimizer,
    mock_interviewer,
    progress_tracker,
    project_suggester,
    quiz_builder,
    resource_vault,
    resume_reviewer,
    skill_gap_analyzer,
    student_profile,
    study_lounge,
)

# (Module Label, Category, Short Card Summary, Render Callable)
MODULE_REGISTRY: list[tuple[str, str, str, Callable[[], None]]] = [
    ("1. Student Profile Management", "Career & AI", "Configure GPA, skills matrix, courses, and projects.", student_profile.render),
    ("2. AI Career Roadmap Generator", "Career & AI", "16-week personalized trajectory from your saved skills.", career_roadmap.render),
    ("3. Skill Gap Analyzer", "Career & AI", "TF-IDF & proficiency gap benchmarking vs. roles.", skill_gap_analyzer.render),
    ("4. Interactive Project Suggester", "Career & AI", "Ranked capstone ideas tailored to close skill gaps.", project_suggester.render),
    ("10. AI Mock Interviewer", "Career & AI", "Chat-based technical & behavioral rubric coaching.", mock_interviewer.render),
    ("16. Skills-Based AI Resume Reviewer", "Career & AI", "NLP skill extraction & bullet-impact scoring.", resume_reviewer.render),
    ("7. Daily Study Planner", "Study & Productivity", "Priority time-blocking synced with your courses.", daily_study_planner.render),
    ("9. Resource Vault", "Study & Productivity", "TF-IDF semantic search over your saved study docs.", resource_vault.render),
    ("11. Collaborative Study Lounge", "Study & Productivity", "Live study pods, AI peer matcher, & shared notes.", study_lounge.render),
    ("12. Focus Timer (Pomodoro)", "Study & Productivity", "Live deep-work intervals logged to your progress.", focus_timer.render),
    ("14. Personalized Quiz Builder", "Study & Productivity", "Adaptive quizzes with instant graded feedback.", quiz_builder.render),
    ("5. Simulated Ambient IoT Sensors", "Campus & IoT", "CO2, thermal, lux, acoustic & comfort telemetry.", ambient_iot_sensors.render),
    ("6. Ambient Light & Sound Optimizer", "Campus & IoT", "Circadian Kelvin & acoustic masking presets.", light_sound_optimizer.render),
    ("13. Automated Attendance Simulator", "Campus & IoT", "What-if absence & recovery margin forecasting.", attendance_simulator.render),
    ("8. Real-time Progress Tracker", "Analytics & Reports", "Multi-dimensional readiness radar & live feed.", progress_tracker.render),
    ("15. Exportable Analytics Reports", "Analytics & Reports", "Downloadable Markdown, JSON, & CSV reports.", analytics_reports.render),
]

CATEGORY_ORDER = [
    "Career & AI",
    "Study & Productivity",
    "Campus & IoT",
    "Analytics & Reports",
]

OVERVIEW_KEY = "0. Campus Hub Overview"


def _nav_button_key(label: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in label)
    return f"nav_btn_{slug.strip('_')}"


def _render_overview() -> None:
    """Render an executive dark-mode SaaS command center reflecting real saved user data."""
    auth = st.session_state["auth"]
    profile = st.session_state["student_profile"]
    readiness = compute_overall_readiness()
    iot_current = st.session_state["iot_state"].get("current")
    ai_cfg = st.session_state["ai_config"]

    display_name = profile.get("name") or auth.get("full_name") or auth.get("username", "Student")
    greeting = f"Welcome, {display_name}" if auth.get("is_first_login", True) else f"Welcome back, {display_name}"

    major_txt = profile.get("major") or "Major Not Configured"
    year_txt = profile.get("academic_year") or "Standing Not Set"
    role_txt = profile.get("target_role") or "Target Role Not Configured"

    with st.container(border=True):
        hero_l, hero_r = st.columns([2.8, 1.2])
        hero_l.title(greeting)
        hero_l.caption(f"{major_txt} · {year_txt} · Target Role: **{role_txt}**")
        hero_r.markdown("**AI Engine Status**")
        hero_r.caption(ai_cfg.get("active_backend", "Local NLP + Rule-Based Engine"))
        if hero_r.button("Configure Student Profile", type="primary", width="stretch"):
            st.session_state["active_module"] = "1. Student Profile Management"
            st.rerun()

    comfort_display = f"{iot_current['comfort_score']}/100" if isinstance(iot_current, dict) else "Not Sampled"
    att_display = f"{readiness['avg_attendance_pct']}%" if profile.get("courses") else "0% (No Courses)"
    skill_display = f"{readiness['skill_readiness_pct']}%" if profile.get("skills") and profile.get("target_role") else "0% (Unconfigured)"

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Readiness Index", f"{readiness['composite_index']}/100")
    m2.metric("Role Skill Fit", skill_display)
    m3.metric("Planner Tasks", f"{readiness['completed_tasks']}/{readiness['total_tasks']}")
    m4.metric("Avg Attendance", att_display)
    m5.metric("Study Comfort (IoT)", comfort_display)

    if readiness["composite_index"] == 0.0 and not profile.get("courses") and not st.session_state.get("study_planner"):
        st.info(
            "Your workspace starts completely clean with zero pre-filled data. "
            "Open **1. Student Profile Management** to save your academic info, skills, and courses, "
            "or start adding tasks in **7. Daily Study Planner**."
        )

    st.divider()

    for category in CATEGORY_ORDER:
        st.subheader(category)
        cat_mods = [m for m in MODULE_REGISTRY if m[1] == category]
        for row_start in range(0, len(cat_mods), 3):
            row_mods = cat_mods[row_start : row_start + 3]
            cols = st.columns(3)
            for idx, (label, _, summary, _) in enumerate(row_mods):
                with cols[idx]:
                    with st.container(border=True):
                        st.markdown(f"**{label}**")
                        st.caption(summary)
                        if st.button("Open Module", key=f"jump_{label}", width="stretch"):
                            st.session_state["active_module"] = label
                            st.rerun()


def _render_sidebar() -> str:
    """Render sidebar with user identity, Logout, collapsible categories, AI Engine, and backup."""
    with st.sidebar:
        auth = st.session_state["auth"]
        profile = st.session_state["student_profile"]
        readiness = compute_overall_readiness()
        active_module = st.session_state.get("active_module", OVERVIEW_KEY)

        display_name = profile.get("name") or auth.get("full_name") or auth.get("username", "Student")
        role_display = profile.get("target_role") or "Target Role Not Set"

        with st.container(border=True):
            st.markdown("### Smart Campus Hub")
            st.markdown(f"**{display_name}** (`@{auth.get('username', '')}`)")
            st.caption(role_display)
            st.progress(
                min(1.0, readiness["composite_index"] / 100.0),
                text=f"Readiness: {readiness['composite_index']}/100",
            )
            if st.button("Logout", key="sidebar_logout_btn", width="stretch"):
                logout_user()
                st.toast("Signed out safely.")
                st.rerun()

        if st.button(
            "Campus Hub Overview",
            key=_nav_button_key(OVERVIEW_KEY),
            type="primary" if active_module == OVERVIEW_KEY else "secondary",
            width="stretch",
        ):
            st.session_state["active_module"] = OVERVIEW_KEY
            st.rerun()

        st.caption("MODULES BY CATEGORY")
        active_cat = next(
            (cat for lbl, cat, _, _ in MODULE_REGISTRY if lbl == active_module),
            CATEGORY_ORDER[0],
        )

        for category in CATEGORY_ORDER:
            cat_mods = [m for m in MODULE_REGISTRY if m[1] == category]
            with st.expander(f"{category} ({len(cat_mods)})", expanded=(category == active_cat and active_module != OVERVIEW_KEY)):
                for label, _, _, _ in cat_mods:
                    is_selected = active_module == label
                    if st.button(
                        label,
                        key=_nav_button_key(label),
                        type="primary" if is_selected else "secondary",
                        width="stretch",
                    ):
                        st.session_state["active_module"] = label
                        st.rerun()

        st.divider()
        with st.expander("AI Engine (Ollama / Local NLP)", expanded=False):
            ai_cfg = st.session_state["ai_config"]
            pref = st.selectbox(
                "Inference Mode",
                ["Auto (Ollama -> NLP Fallback)", "Force Local NLP Fallback"],
                index=0 if ai_cfg["mode_preference"].startswith("Auto") else 1,
            )
            ai_cfg["mode_preference"] = pref
            ollama_url = st.text_input("Ollama Endpoint", value=ai_cfg["ollama_url"])
            ai_cfg["ollama_url"] = ollama_url

            if ai_cfg["available_models"]:
                model_choice = st.selectbox("Local Model", ai_cfg["available_models"])
                ai_cfg["ollama_model"] = model_choice
            else:
                ai_cfg["ollama_model"] = st.text_input("Ollama Model Name", value=ai_cfg["ollama_model"])

            if st.button("Probe Local Ollama", width="stretch"):
                ok, models, status_msg = probe_ollama(ollama_url)
                ai_cfg["ollama_available"] = ok
                ai_cfg["available_models"] = models
                if ok and models and ai_cfg["ollama_model"] not in models:
                    ai_cfg["ollama_model"] = models[0]
                ai_cfg["last_checked"] = status_msg
                ai_cfg["active_backend"] = (
                    f"Ollama ({ai_cfg['ollama_model']})"
                    if ok and pref.startswith("Auto")
                    else "Local NLP + Rule-Based Engine"
                )
                st.toast(status_msg)
                st.rerun()

            active_label = (
                f"Ollama ({ai_cfg['ollama_model']})"
                if ai_cfg["ollama_available"] and pref.startswith("Auto")
                else "Local NLP + Rule-Based Engine"
            )
            st.caption(f"Active Backend: **{active_label}**")
            st.caption(f"Status: {ai_cfg['last_checked']}")

        with st.expander("Workspace Backup & Reset", expanded=False):
            st.download_button(
                "Export Workspace JSON",
                data=export_state_json().encode("utf-8"),
                file_name=f"smart_campus_hub_{auth.get('username', 'user')}.json",
                mime="application/json",
                width="stretch",
            )
            backup_file = st.file_uploader("Restore Workspace JSON", type=["json"], key="restore_json_uploader")
            if backup_file is not None:
                if st.button("Apply Backup", width="stretch"):
                    ok, msg = import_state_json(backup_file.read().decode("utf-8", errors="ignore"))
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)
            if st.button("Clear My Workspace Data", width="stretch"):
                reset_all_state()
                st.toast("Your workspace has been cleared to an empty state.")
                st.rerun()

    return st.session_state.get("active_module", OVERVIEW_KEY)


def main() -> None:
    """Application entrypoint enforcing authentication gate, SQLite sync, and routing."""
    st.set_page_config(
        page_title="Smart Campus Hub",
        page_icon=":material/school:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_db()
    init_session_state()
    apply_dark_saas_theme()

    if not st.session_state["auth"].get("authenticated"):
        auth_ui.render_auth_gate()
        st.stop()

    if "active_module" not in st.session_state:
        st.session_state["active_module"] = OVERVIEW_KEY

    selected = _render_sidebar()

    if selected == OVERVIEW_KEY:
        _render_overview()
        return

    route_map = {label: fn for label, _, _, fn in MODULE_REGISTRY}
    render_fn = route_map.get(selected, _render_overview)
    render_fn()


if __name__ == "__main__":
    main()
