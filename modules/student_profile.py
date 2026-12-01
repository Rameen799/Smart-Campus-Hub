"""Module 1: Student Profile Management."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.knowledge_base import ALL_SKILLS, SKILL_CATEGORIES, TARGET_ROLES
from core.state_manager import compute_overall_readiness, log_activity, save_current_user_state
from core.ui_theme import style_plotly_dark


def render() -> None:
    """Render Student Profile Management with reactive cross-module state and SQLite persistence."""
    st.header("1. Student Profile Management")
    st.caption(
        "Enter and save your academic identity, verified skill proficiencies, portfolio projects, "
        "and enrolled courses. Data persists to your account in SQLite."
    )

    profile = st.session_state["student_profile"]
    readiness = compute_overall_readiness()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Target Role", profile["target_role"] or "Not Configured")
    c2.metric("Current GPA", f"{profile['gpa']:.2f}" if profile["gpa"] > 0 else "Not Set")
    c3.metric("Tracked Skills", len([v for v in profile["skills"].values() if v > 0]))
    c4.metric("Role Readiness", f"{readiness['skill_readiness_pct']}%")

    tab_identity, tab_skills, tab_portfolio = st.tabs(
        ["Academic Identity", "Skills Inventory", "Projects & Courses"]
    )

    with tab_identity:
        with st.container(border=True):
            with st.form("profile_identity_form"):
                col_a, col_b = st.columns(2)
                name = col_a.text_input("Full Name", value=profile["name"], placeholder="Your full name")
                student_id = col_b.text_input("Student ID", value=profile["student_id"], placeholder="e.g., STU-2026-0142")
                major = col_a.text_input("Major / Concentration", value=profile["major"], placeholder="e.g., Computer Science")
                year_options = ["", "Freshman (Year 1)", "Sophomore (Year 2)", "Junior (Year 3)", "Senior (Year 4)", "Graduate"]
                current_year_idx = year_options.index(profile["academic_year"]) if profile["academic_year"] in year_options else 0
                academic_year = col_b.selectbox(
                    "Academic Standing",
                    year_options,
                    index=current_year_idx,
                    format_func=lambda x: x if x else "Select Academic Standing...",
                )

                gpa = col_a.number_input("Cumulative GPA", min_value=0.0, max_value=4.0, value=float(profile["gpa"]), step=0.01)
                weekly_goal = col_b.number_input(
                    "Weekly Study Goal (Hours)",
                    min_value=0.0,
                    max_value=80.0,
                    value=float(profile["weekly_study_goal_hours"]),
                    step=1.0,
                )
                role_list = [""] + list(TARGET_ROLES.keys())
                role_idx = role_list.index(profile["target_role"]) if profile["target_role"] in role_list else 0
                target_role = st.selectbox(
                    "Primary Target Career Role",
                    role_list,
                    index=role_idx,
                    format_func=lambda x: x if x else "Select Target Career Role...",
                )
                bio = st.text_area(
                    "Academic & Career Bio",
                    value=profile["bio"],
                    placeholder="Briefly describe your academic focus and career interests...",
                    height=90,
                )

                submitted = st.form_submit_button("Save Profile Changes", type="primary")
                if submitted:
                    role_changed = target_role != profile["target_role"]
                    profile["name"] = name.strip() or profile["name"]
                    profile["student_id"] = student_id.strip()
                    profile["major"] = major.strip()
                    profile["academic_year"] = academic_year
                    profile["gpa"] = round(float(gpa), 2)
                    profile["weekly_study_goal_hours"] = float(weekly_goal)
                    profile["target_role"] = target_role
                    profile["bio"] = bio.strip()
                    if role_changed:
                        st.session_state["roadmap_cache"] = None
                        st.session_state["mock_interview"]["role"] = target_role
                    log_activity("Student Profile", f"Saved profile ({target_role or 'No role yet'})", "Saved")
                    st.toast("Student profile saved to your account.")
                    st.rerun()

    with tab_skills:
        col_edit, col_chart = st.columns([1.2, 1.0])
        with col_edit:
            with st.container(border=True):
                st.subheader("Update Skill Proficiencies (1 = Novice, 5 = Expert)")
                selected_category = st.selectbox("Skill Category", list(SKILL_CATEGORIES.keys()))
                cat_skills = SKILL_CATEGORIES[selected_category]
                with st.form("skills_update_form"):
                    updated_levels: dict[str, int] = {}
                    for sk in cat_skills:
                        updated_levels[sk] = st.slider(
                            sk,
                            min_value=0,
                            max_value=5,
                            value=int(profile["skills"].get(sk, 0)),
                            key=f"slider_skill_{sk}",
                        )
                    if st.form_submit_button("Save Category Skills", type="primary"):
                        for sk, val in updated_levels.items():
                            if val > 0:
                                profile["skills"][sk] = val
                            elif sk in profile["skills"]:
                                del profile["skills"][sk]
                        st.session_state["roadmap_cache"] = None
                        log_activity("Student Profile", f"Saved {selected_category} skills", "Skills Updated")
                        st.toast(f"Saved {selected_category} skill levels.")
                        st.rerun()

                with st.expander("Add Custom Skill"):
                    custom_sk = st.text_input("Custom Skill Name", placeholder="e.g., Kubernetes or GraphQL")
                    custom_lvl = st.slider("Proficiency Level", 1, 5, 3, key="custom_skill_lvl")
                    if st.button("Add Custom Skill"):
                        if custom_sk.strip():
                            profile["skills"][custom_sk.strip()] = custom_lvl
                            log_activity("Student Profile", f"Added skill: {custom_sk.strip()} ({custom_lvl}/5)", "Added")
                            st.toast(f"Added {custom_sk.strip()}.")
                            st.rerun()

        with col_chart:
            with st.container(border=True):
                st.subheader("Skill Footprint")
                active_skills = [
                    {"Skill": s, "Level": lvl}
                    for s, lvl in profile["skills"].items()
                    if lvl > 0
                ]
                if active_skills:
                    df_sk = pd.DataFrame(active_skills).sort_values("Level", ascending=True).tail(12)
                    fig = px.bar(
                        df_sk,
                        x="Level",
                        y="Skill",
                        orientation="h",
                        range_x=[0, 5],
                        color="Level",
                        color_continuous_scale=["#8B5CF6", "#00F5D4"],
                        height=420,
                    )
                    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
                    style_plotly_dark(fig)
                    st.plotly_chart(fig, width="stretch")
                else:
                    st.info("No skills saved yet. Adjust sliders on the left and click Save Category Skills.")

    with tab_portfolio:
        col_proj, col_course = st.columns(2)
        with col_proj:
            with st.container(border=True):
                st.subheader("Portfolio Projects")
                if not profile["projects"]:
                    st.info("No portfolio projects saved yet.")
                for idx, proj in enumerate(profile["projects"]):
                    with st.expander(f"{proj['title']} ({proj['status']})", expanded=idx == 0):
                        st.write(f"**Target Role:** {proj['role']}")
                        st.write(f"**Skills:** {', '.join(proj['skills_used'])}")
                        st.write(f"**Impact:** {proj['impact']}")
                        if st.button("Remove Project", key=f"del_proj_{idx}"):
                            removed = profile["projects"].pop(idx)
                            log_activity("Student Profile", f"Removed project: {removed['title']}", "Updated")
                            st.rerun()

                st.divider()
                with st.form("add_project_form"):
                    st.markdown("**Add Portfolio Project**")
                    p_title = st.text_input("Project Title", placeholder="e.g., Campus Energy Predictor")
                    p_role = st.selectbox("Aligned Role", list(TARGET_ROLES.keys()), key="add_proj_role")
                    p_skills = st.multiselect("Skills Applied", ALL_SKILLS)
                    p_status = st.selectbox("Status", ["Completed", "In Progress", "Planned"])
                    p_impact = st.text_input("Measurable Outcome / Impact", placeholder="e.g., Reduced error by 18%")
                    if st.form_submit_button("Add Project", type="primary"):
                        if p_title.strip():
                            profile["projects"].append(
                                {
                                    "title": p_title.strip(),
                                    "role": p_role,
                                    "skills_used": p_skills or ["Python"],
                                    "status": p_status,
                                    "impact": p_impact.strip() or "Applied engineering project.",
                                }
                            )
                            st.session_state["roadmap_cache"] = None
                            log_activity("Student Profile", f"Added project: {p_title.strip()}", "+1 Project")
                            st.toast("Project added to portfolio.")
                            st.rerun()

        with col_course:
            with st.container(border=True):
                st.subheader("Enrolled Courses (Synced with Attendance)")
                if profile["courses"]:
                    df_courses = pd.DataFrame(profile["courses"])
                    df_courses["Rate %"] = (
                        df_courses["attended"] / df_courses["total_classes"].clip(lower=1) * 100
                    ).where(df_courses["total_classes"] > 0, 0.0).round(1)
                    st.dataframe(
                        df_courses[["code", "name", "credits", "attended", "total_classes", "Rate %", "target_pct"]],
                        hide_index=True,
                        width="stretch",
                    )
                    del_idx = st.selectbox(
                        "Remove Course",
                        range(len(profile["courses"])),
                        format_func=lambda i: f"{profile['courses'][i]['code']} — {profile['courses'][i]['name']}",
                    )
                    if st.button("Remove Selected Course"):
                        removed_c = profile["courses"].pop(del_idx)
                        log_activity("Student Profile", f"Removed course {removed_c['code']}", "Updated")
                        st.rerun()
                else:
                    st.info("No courses enrolled yet. Add your actual courses and attendance below.")

                with st.form("add_course_form"):
                    st.markdown("**Enroll in Course**")
                    c_code = st.text_input("Course Code", placeholder="e.g., CS410")
                    c_name = st.text_input("Course Title", placeholder="e.g., Distributed Systems")
                    c_col1, c_col2 = st.columns(2)
                    c_credits = c_col1.number_input("Credits", 1, 6, 3)
                    c_target = c_col2.number_input("Min Attendance %", 50, 95, 75)
                    c_col3, c_col4 = st.columns(2)
                    c_attended = c_col3.number_input("Classes Attended So Far", 0, 200, 0)
                    c_total = c_col4.number_input("Total Classes Held So Far", 0, 200, 0)
                    if st.form_submit_button("Add Course", type="primary"):
                        if c_code.strip() and c_name.strip():
                            tot_val = max(int(c_total), int(c_attended))
                            profile["courses"].append(
                                {
                                    "code": c_code.strip().upper(),
                                    "name": c_name.strip(),
                                    "credits": int(c_credits),
                                    "attended": int(c_attended),
                                    "total_classes": tot_val,
                                    "target_pct": int(c_target),
                                }
                            )
                            save_current_user_state()
                            log_activity("Student Profile", f"Enrolled in {c_code.strip().upper()}", "Course Added")
                            st.toast(f"Added {c_code.strip().upper()}.")
                            st.rerun()
