"""Module 2: AI Career Roadmap Generator."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from core.ai_engine import generate_career_roadmap
from core.knowledge_base import TARGET_ROLES
from core.state_manager import log_activity


def render() -> None:
    """Render personalized AI Career Roadmap analyzing saved skills, projects, and market trends."""
    st.header("2. AI Career Roadmap Generator")
    st.caption(
        "Synthesizes your saved Student Profile skills, portfolio projects, and current market trends "
        "into a phased 16-week execution plan powered by Ollama or Local NLP."
    )

    profile = st.session_state["student_profile"]
    ai_config = st.session_state["ai_config"]
    roles = [""] + list(TARGET_ROLES.keys())
    default_idx = roles.index(profile["target_role"]) if profile["target_role"] in roles else 0

    with st.container(border=True):
        col_r, col_btn = st.columns([2.2, 1.0])
        selected_role = col_r.selectbox(
            "Target Career Trajectory",
            roles,
            index=default_idx,
            format_func=lambda x: x if x else "Select a Target Role...",
        )
        regenerate = col_btn.button(
            "Generate Roadmap",
            type="primary",
            disabled=not bool(selected_role),
            width="stretch",
        )

    if not selected_role:
        st.info(
            "No target role configured yet. Select a role above or save your Target Career Role "
            "in **1. Student Profile Management**, then click **Generate Roadmap**."
        )
        return

    cache = st.session_state.get("roadmap_cache")
    if regenerate:
        with st.spinner("Analyzing profile, project portfolio, and market trends..."):
            roadmap = generate_career_roadmap(profile, selected_role, ai_config)
            st.session_state["roadmap_cache"] = roadmap
            log_activity("AI Career Roadmap", f"Generated roadmap for {selected_role}", "Roadmap Ready")
    elif cache is not None and cache.get("target_role") == selected_role:
        roadmap = cache
    else:
        st.info(f"Click **Generate Roadmap** to build a personalized 16-week path for **{selected_role}**.")
        return

    st.info(f"**Active AI Engine:** {roadmap['backend_used']} | **Outlook:** {roadmap['growth_outlook']}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Market Demand Index", f"{roadmap['market_demand_score']}/100")
    m2.metric("Role Skill Coverage", f"{roadmap['coverage_pct']}%")
    m3.metric("NLP Profile Match", f"{roadmap['nlp_alignment_pct']}%")
    m4.metric("Median Entry Salary", roadmap["median_entry_salary"])

    with st.container(border=True):
        st.subheader("Strategic Coaching Summary")
        st.write(roadmap["narrative"])
        st.markdown("**High-Signal Market Trends to Integrate:**")
        for trend in roadmap["trending_topics"]:
            st.markdown(f"- {trend}")

    st.subheader("16-Week Phased Execution Plan")
    today = datetime.now().strftime("%Y-%m-%d")
    for idx, phase in enumerate(roadmap["phases"]):
        with st.container(border=True):
            p_col1, p_col2 = st.columns([3, 1])
            p_col1.markdown(f"### {phase['phase']}")
            p_col2.markdown(f"**Timeline:** `{phase['timeline']}`")
            st.write(f"**Focus Skills:** {', '.join(phase['focus_skills'])}")
            for m_idx, milestone in enumerate(phase["milestones"]):
                mc1, mc2 = st.columns([4, 1])
                mc1.markdown(f"- {milestone}")
                if mc2.button("Send to Planner", key=f"rm_plan_{idx}_{m_idx}"):
                    st.session_state["study_planner"].append(
                        {
                            "id": f"rm-{idx}-{m_idx}-{len(st.session_state['study_planner'])+1}",
                            "title": milestone[:75],
                            "course": f"Career Roadmap — {selected_role}",
                            "priority": "High" if idx == 0 else "Medium",
                            "duration_min": 45,
                            "time_block": "18:00 - 18:45",
                            "completed": False,
                            "date": today,
                        }
                    )
                    log_activity("AI Career Roadmap", "Queued milestone to Daily Study Planner", "+1 Task")
                    st.toast("Milestone added to Daily Study Planner!")
