"""Module 13: Automated Attendance Simulator."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.state_manager import log_activity, save_current_user_state
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def _classes_needed_for_target(attended: int, total: int, target_pct: float) -> int:
    """Calculate consecutive attended classes needed to reach target_pct."""
    t = target_pct / 100.0
    if total > 0 and (attended / total) >= t:
        return 0
    if t >= 1.0:
        return 999
    needed = math.ceil((t * total - attended) / (1.0 - t))
    return max(0, needed)


def _safe_skips_available(attended: int, total: int, target_pct: float) -> int:
    """Calculate how many upcoming classes can be missed while staying >= target_pct."""
    t = target_pct / 100.0
    if t <= 0 or total == 0:
        return 0
    max_total = math.floor(attended / t)
    return max(0, max_total - total)


def render() -> None:
    """Render Automated Attendance Simulator with live course tracking & what-if forecasting."""
    st.header("13. Automated Attendance Simulator")
    st.caption(
        "Track real-time attendance across your enrolled courses and simulate future absences "
        "or recovery streaks before crossing institutional thresholds."
    )

    courses: list[dict] = st.session_state["student_profile"]["courses"]
    if not courses:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Enrolled Courses", 0)
        m2.metric("Average Attendance", "0%")
        m3.metric("At-Risk Courses", 0)
        m4.metric("Total Safe Skips", 0)
        st.info("No courses enrolled yet. Add your courses and initial attendance in **1. Student Profile Management**.")
        return

    rows = []
    for c in courses:
        tot = int(c["total_classes"])
        att = int(c["attended"])
        pct = round(att / tot * 100.0, 1) if tot > 0 else 0.0
        tgt = float(c["target_pct"])
        rows.append(
            {
                "Code": c["code"],
                "Course": c["name"],
                "Attended": att,
                "Total": tot,
                "Current %": pct,
                "Target %": tgt,
                "Safe Skips Left": _safe_skips_available(att, tot, tgt),
                "Recovery Needed": _classes_needed_for_target(att, tot, tgt),
                "Status": "Healthy" if (tot == 0 or pct >= tgt) else "At Risk",
            }
        )
    df_att = pd.DataFrame(rows)

    avg_att = round(df_att["Current %"].mean(), 1)
    at_risk_count = int((df_att["Status"] == "At Risk").sum())

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Enrolled Courses", len(courses))
    m2.metric("Average Attendance", f"{avg_att}%")
    m3.metric("At-Risk Courses", at_risk_count)
    m4.metric("Total Safe Skips", int(df_att["Safe Skips Left"].sum()))

    col_log, col_sim = st.columns([1.2, 1.0])

    with col_log:
        with st.container(border=True):
            st.subheader("Quick Attendance Logger")
            for idx, c in enumerate(courses):
                row = rows[idx]
                c_l, c_m, c_p, c_a = st.columns([2.2, 1.0, 0.8, 0.8])
                c_l.markdown(f"**{c['code']} — {c['name']}**")
                c_l.caption(f"{row['Attended']}/{row['Total']} classes | Target: {int(row['Target %'])}% | {row['Status']}")
                c_m.metric("Rate", f"{row['Current %']}%")
                if c_p.button("+Present", key=f"att_p_{c['code']}_{idx}", width="stretch"):
                    c["attended"] += 1
                    c["total_classes"] += 1
                    save_current_user_state()
                    log_activity("Attendance Simulator", f"Marked Present in {c['code']}", "Present")
                    st.rerun()
                if c_a.button("+Absent", key=f"att_a_{c['code']}_{idx}", width="stretch"):
                    c["total_classes"] += 1
                    save_current_user_state()
                    log_activity("Attendance Simulator", f"Marked Absent in {c['code']}", "Absent")
                    st.rerun()

    with col_sim:
        with st.container(border=True):
            st.subheader("What-If Forecast Simulator")
            course_labels = [f"{c['code']} — {c['name']}" for c in courses]
            sel_idx = st.selectbox("Select Course to Simulate", range(len(courses)), format_func=lambda i: course_labels[i])
            sel_course = courses[sel_idx]

            sim_attend = st.slider("Future Classes You Will Attend", 0, 20, 4)
            sim_miss = st.slider("Future Classes You Might Miss", 0, 15, 2)

            proj_att = int(sel_course["attended"]) + sim_attend
            proj_tot = int(sel_course["total_classes"]) + sim_attend + sim_miss
            cur_pct = round(sel_course["attended"] / sel_course["total_classes"] * 100.0, 1) if sel_course["total_classes"] > 0 else 0.0
            proj_pct = round(proj_att / proj_tot * 100.0, 1) if proj_tot > 0 else 0.0
            tgt = float(sel_course["target_pct"])

            s1, s2 = st.columns(2)
            s1.metric("Current %", f"{cur_pct}%")
            s2.metric("Projected %", f"{proj_pct}%", delta=f"{proj_pct - cur_pct:+.1f}%")

            if proj_pct >= tgt:
                extra_skips = _safe_skips_available(proj_att, proj_tot, tgt)
                st.success(
                    f"Projected attendance ({proj_pct}%) stays **above** the {int(tgt)}% target "
                    f"(margin: {extra_skips} additional safe skip(s))."
                )
            else:
                needed = _classes_needed_for_target(proj_att, proj_tot, tgt)
                st.error(
                    f"Projected attendance ({proj_pct}%) drops **below** the {int(tgt)}% threshold! "
                    f"You would need **{needed} consecutive attended class(es)** afterward to recover."
                )

    with st.container(border=True):
        st.subheader("Attendance Health vs. Required Threshold")
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Current %", x=df_att["Code"], y=df_att["Current %"], marker_color=NEON_CYAN))
        fig.add_trace(go.Bar(name="Required Target %", x=df_att["Code"], y=df_att["Target %"], marker_color=ELECTRIC_PURPLE))
        fig.update_layout(
            barmode="group",
            yaxis=dict(range=[0, 105], title="Attendance %"),
            height=300,
            margin=dict(l=10, r=10, t=20, b=10),
        )
        style_plotly_dark(fig)
        st.plotly_chart(fig, width="stretch")
