"""Module 8: Real-time Progress Tracker."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.state_manager import compute_overall_readiness
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def render() -> None:
    """Display live cross-module academic, career, focus, and environmental progress."""
    st.header("8. Real-time Progress Tracker")
    st.caption(
        "Live telemetry aggregating your saved Skill Readiness, Study Planner execution, "
        "Pomodoro Focus minutes, Quiz accuracy, Attendance health, and IoT Comfort."
    )

    metrics = compute_overall_readiness()
    profile = st.session_state["student_profile"]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Composite Index", f"{metrics['composite_index']}/100")
    c2.metric("Role Skill Fit", f"{metrics['skill_readiness_pct']}%")
    c3.metric("Planner Done", f"{metrics['planner_completion_pct']}%")
    c4.metric("Avg Attendance", f"{metrics['avg_attendance_pct']}%")
    c5.metric("Focus Logged", f"{metrics['focus_minutes']} min")

    if metrics["composite_index"] == 0.0 and not st.session_state.get("activity_log"):
        st.info(
            "No activity or metrics recorded yet. Start by saving your profile (Module 1), "
            "adding planner tasks (Module 7), logging focus blocks (Module 12), or taking a quiz (Module 14)."
        )

    col_radar, col_vel = st.columns(2)
    with col_radar:
        with st.container(border=True):
            st.subheader("Multi-Dimensional Readiness Radar")
            categories = [
                "Role Skill Fit",
                "Planner Execution",
                "Attendance Health",
                "Quiz Accuracy",
                "Study Comfort (IoT)",
            ]
            values = [
                metrics["skill_readiness_pct"],
                metrics["planner_completion_pct"],
                metrics["avg_attendance_pct"],
                metrics["avg_quiz_pct"],
                metrics["comfort_score"],
            ]
            fig_radar = go.Figure(
                data=go.Scatterpolar(
                    r=values + [values[0]],
                    theta=categories + [categories[0]],
                    fill="toself",
                    fillcolor="rgba(0, 245, 212, 0.16)",
                    line_color=NEON_CYAN,
                )
            )
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="rgba(14,17,23,0.55)",
                    radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(139, 92, 246, 0.25)"),
                    angularaxis=dict(gridcolor="rgba(139, 92, 246, 0.25)"),
                ),
                showlegend=False,
                height=380,
                margin=dict(l=35, r=35, t=25, b=25),
            )
            style_plotly_dark(fig_radar)
            st.plotly_chart(fig_radar, width="stretch")

    with col_vel:
        with st.container(border=True):
            st.subheader("Weekly Study Goal vs. Logged Output")
            goal_hours = float(profile.get("weekly_study_goal_hours", 0.0) or 0.0)
            completed_planner_min = sum(
                int(t["duration_min"]) for t in st.session_state["study_planner"] if t["completed"]
            )
            logged_total_min = metrics["focus_minutes"] + completed_planner_min
            if goal_hours > 0:
                goal_min = goal_hours * 60.0
                pct_goal = min(100.0, round((logged_total_min / goal_min) * 100.0, 1))
                st.progress(pct_goal / 100.0, text=f"{logged_total_min} / {int(goal_min)} weekly minutes ({pct_goal}%)")
            else:
                st.caption(f"Logged study output: {logged_total_min} min (set a weekly study goal in Module 1).")

            quiz_hist = st.session_state["quiz_state"].get("history", [])
            if quiz_hist:
                df_q = pd.DataFrame(quiz_hist)
                df_q["Attempt"] = [f"#{i+1} {r['topic'][:12]}" for i, r in df_q.iterrows()]
                fig_q = px.bar(
                    df_q,
                    x="Attempt",
                    y="pct",
                    range_y=[0, 105],
                    color="pct",
                    color_continuous_scale=[ELECTRIC_PURPLE, NEON_CYAN],
                    height=290,
                    title="Recent Quiz Score Trajectory (%)",
                )
                fig_q.update_layout(margin=dict(l=10, r=10, t=40, b=10), coloraxis_showscale=False)
                style_plotly_dark(fig_q)
                st.plotly_chart(fig_q, width="stretch")
            else:
                st.info("No quiz attempts recorded yet. Complete a quiz in Module 14 to chart your scores.")

    with st.container(border=True):
        st.subheader("Cross-Module Live Activity Feed")
        logs = st.session_state["activity_log"]
        if logs:
            st.dataframe(pd.DataFrame(logs[:15]), hide_index=True, width="stretch")
        else:
            st.info("No activity recorded yet.")
