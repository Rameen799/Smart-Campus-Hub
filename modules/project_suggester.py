"""Module 4: Interactive Project Suggester."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from core.ai_engine import suggest_projects
from core.knowledge_base import TARGET_ROLES
from core.state_manager import log_activity


def render() -> None:
    """Recommend personalized portfolio projects ranked by skill-gap closure & NLP fit."""
    st.header("4. Interactive Project Suggester")
    st.caption(
        "Discovers high-impact capstone and portfolio projects tailored to your target role, "
        "saved skill gaps, and personal technical interests."
    )

    profile = st.session_state["student_profile"]
    ai_config = st.session_state["ai_config"]
    roles = [""] + list(TARGET_ROLES.keys())
    default_idx = roles.index(profile["target_role"]) if profile["target_role"] in roles else 0

    with st.container(border=True):
        c1, c2, c3 = st.columns([1.2, 1.0, 1.5])
        selected_role = c1.selectbox(
            "Target Role",
            roles,
            index=default_idx,
            format_func=lambda x: x if x else "Select Target Role...",
        )
        difficulty = c2.selectbox("Difficulty", ["All", "Beginner", "Intermediate", "Advanced"])
        interest_query = c3.text_input(
            "Interest / Domain Keyword (optional)",
            placeholder="e.g., campus sustainability, RAG, cybersecurity",
        )

    if not selected_role:
        st.info("Select a Target Role above (or configure one in **1. Student Profile Management**) to view project recommendations.")
        return

    ranked_projects, custom_pitch, backend_used = suggest_projects(
        profile["skills"],
        selected_role,
        difficulty=difficulty,
        interest_query=interest_query,
        ai_config=ai_config,
    )

    if custom_pitch:
        with st.container(border=True):
            st.subheader("Custom AI Project Pitch")
            st.caption(f"Generated via {backend_used}")
            st.markdown(custom_pitch)

    st.subheader(f"Recommended Projects ({len(ranked_projects)})")
    saved_ids: list[str] = st.session_state["saved_projects"]
    today = datetime.now().strftime("%Y-%m-%d")

    for proj in ranked_projects:
        with st.container(border=True):
            top_l, top_r = st.columns([3, 1])
            top_l.markdown(f"### {proj['title']}")
            top_r.metric("Skill-Gap Fit", f"{proj['fit_score']}%")
            st.write(
                f"**Difficulty:** {proj['difficulty']} | **Est. Effort:** {proj['estimated_hours']} hrs | "
                f"**Closes Gaps:** {', '.join(proj['closes_gaps']) if proj['closes_gaps'] else 'Reinforces Core Stack'}"
            )
            st.write(proj["summary"])

            with st.expander("View Architecture Deliverables & Skills"):
                st.write(f"**Skills Used:** {', '.join(proj['skills'])}")
                for d in proj["deliverables"]:
                    st.markdown(f"- {d}")

            b1, b2, b3 = st.columns(3)
            is_saved = proj["id"] in saved_ids
            save_label = "Bookmarked" if is_saved else "Bookmark Idea"
            if b1.button(save_label, key=f"save_proj_{proj['id']}", disabled=is_saved, width="stretch"):
                saved_ids.append(proj["id"])
                log_activity("Project Suggester", f"Bookmarked project: {proj['title']}", "Bookmarked")
                st.toast("Project bookmarked!")
                st.rerun()

            if b2.button("Add to My Portfolio", key=f"port_proj_{proj['id']}", width="stretch"):
                existing = {p["title"] for p in profile["projects"]}
                if proj["title"] not in existing:
                    profile["projects"].append(
                        {
                            "title": proj["title"],
                            "role": selected_role,
                            "skills_used": proj["skills"],
                            "status": "Planned",
                            "impact": proj["summary"],
                        }
                    )
                    st.session_state["roadmap_cache"] = None
                    log_activity("Project Suggester", f"Added '{proj['title']}' to Profile Portfolio", "+1 Project")
                    st.toast("Added to Student Profile Portfolio!")
                else:
                    st.toast("Already in your Student Profile Portfolio.")

            if b3.button("Queue Deliverables to Planner", key=f"plan_proj_{proj['id']}", width="stretch"):
                for d_idx, deliv in enumerate(proj["deliverables"]):
                    st.session_state["study_planner"].append(
                        {
                            "id": f"prj-{proj['id']}-{d_idx}-{len(st.session_state['study_planner'])+1}",
                            "title": f"[{proj['title'][:22]}...] {deliv}",
                            "course": "Portfolio Capstone",
                            "priority": "Medium",
                            "duration_min": 60,
                            "time_block": "19:00 - 20:00",
                            "completed": False,
                            "date": today,
                        }
                    )
                log_activity("Project Suggester", f"Queued deliverables for {proj['title']}", "+3 Tasks")
                st.toast("Project deliverables queued in Daily Study Planner!")
