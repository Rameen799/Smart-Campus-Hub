"""Module 15: Exportable Analytics Reports."""

from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ai_engine import analyze_skill_gaps
from core.knowledge_base import TARGET_ROLES
from core.state_manager import compute_overall_readiness, log_activity
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def _build_markdown_report() -> str:
    profile = st.session_state["student_profile"]
    metrics = compute_overall_readiness()
    target_role = profile.get("target_role", "")
    has_role = target_role in TARGET_ROLES
    gaps = analyze_skill_gaps(profile.get("skills", {}), target_role) if has_role else None
    iot = st.session_state["iot_state"].get("current")
    tasks = st.session_state["study_planner"]
    quiz_hist = st.session_state["quiz_state"].get("history", [])

    lines = [
        "# Smart Campus Hub — Student Analytics Report",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Student:** {profile.get('name') or 'Not Set'} (`{profile.get('student_id') or 'N/A'}`) | **Major:** {profile.get('major') or 'Not Set'} | **GPA:** {profile.get('gpa', 0.0)}",
        f"**Target Role:** {target_role or 'Not Configured'}",
        "",
        "## 1. Executive Readiness KPIs",
        f"- **Composite Readiness Index:** {metrics['composite_index']}/100",
        f"- **Role Skill Coverage:** {metrics['skill_readiness_pct']}%"
        + (f" (NLP Alignment: {gaps['nlp_alignment_pct']}%)" if gaps else " (Target role not set)"),
        f"- **Daily Study Planner Completion:** {metrics['completed_tasks']}/{metrics['total_tasks']} ({metrics['planner_completion_pct']}%)",
        f"- **Average Course Attendance:** {metrics['avg_attendance_pct']}% (At-Risk Courses: {metrics['at_risk_courses']})",
        f"- **Quiz Average:** {metrics['avg_quiz_pct']}% across {metrics['quizzes_taken']} quiz(zes)",
        f"- **Focus Timer Logged:** {metrics['focus_minutes']} minutes ({metrics['focus_sessions']} sessions)",
        (
    f"- **Study Environment Comfort (IoT):** {iot['comfort_score']}/100 ({iot['space']})"
    if isinstance(iot, dict)
    else "- **Study Environment Comfort (IoT):** Not Sampled"
),
        "## 2. Priority Skill Gaps",
    ]
    if gaps is None:
        lines.append("- Configure a Target Role and skills in Student Profile Management to compute skill gaps.")
    elif gaps["critical_gaps"] or gaps["moderate_gaps"]:
        for row in gaps["rows"]:
            if row["Gap"] > 0:
                lines.append(
                    f"- **{row['Skill']}** ({row['Priority']}): Level {row['Current Level']}/{row['Target Level']} (Gap: {row['Gap']})"
                )
    else:
        lines.append("- All benchmark skills for the target role are on target.")

    lines.extend(["", "## 3. Course Attendance Summary"])
    if profile.get("courses"):
        for c in profile["courses"]:
            rate = round(c["attended"] / c["total_classes"] * 100.0, 1) if c["total_classes"] > 0 else 0.0
            lines.append(f"- **{c['code']} ({c['name']}):** {rate}% ({c['attended']}/{c['total_classes']}, Target {c['target_pct']}%)")
    else:
        lines.append("- No enrolled courses saved yet.")

    lines.extend(["", "## 4. Recent Quiz & Study Execution"])
    if not quiz_hist and not tasks:
        lines.append("- No quizzes or study tasks recorded yet.")
    for q in quiz_hist[-5:]:
        lines.append(f"- Quiz `{q['topic']}`: {q['score']}/{q['total']} ({q['pct']}%) on {q['date']}")
    for t in tasks[:6]:
        status = "Done" if t["completed"] else "Pending"
        lines.append(f"- [{status}] {t['title']} ({t['duration_min']} min, {t['priority']})")

    return "\n".join(lines)


def render() -> None:
    """Render cross-module Analytics Reports with CSV, JSON, and Markdown exports."""
    st.header("15. Exportable Analytics Reports")
    st.caption(
        "Consolidated cross-module intelligence report built solely from your saved data, "
        "with downloadable Markdown briefs, CSV datasets, and JSON telemetry snapshots."
    )

    profile = st.session_state["student_profile"]
    metrics = compute_overall_readiness()
    target_role = profile.get("target_role", "")
    has_role = target_role in TARGET_ROLES
    gaps = analyze_skill_gaps(profile.get("skills", {}), target_role) if has_role else None

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Composite Index", f"{metrics['composite_index']}/100")
    m2.metric("Skill Readiness", f"{metrics['skill_readiness_pct']}%")
    m3.metric("Attendance Avg", f"{metrics['avg_attendance_pct']}%")
    m4.metric("Focus Minutes", f"{metrics['focus_minutes']}m")

    df_gaps = pd.DataFrame(gaps["rows"]) if gaps else pd.DataFrame(columns=["Skill", "Current Level", "Target Level", "Gap", "Coverage %", "Priority"])
    df_courses = pd.DataFrame(profile["courses"])
    if not df_courses.empty:
        df_courses["attendance_pct"] = (
            df_courses["attended"] / df_courses["total_classes"].clip(lower=1) * 100.0
        ).where(df_courses["total_classes"] > 0, 0.0).round(1)

    c_left, c_right = st.columns(2)
    with c_left:
        with st.container(border=True):
            st.subheader("Role Skill Coverage Distribution")
            if not df_gaps.empty and profile.get("skills"):
                fig_sk = px.bar(
                    df_gaps,
                    x="Coverage %",
                    y="Skill",
                    orientation="h",
                    color="Priority",
                    color_discrete_map={
                        "On Target": NEON_CYAN,
                        "Moderate": ELECTRIC_PURPLE,
                        "Critical": "#F43F5E",
                    },
                    height=340,
                )
                fig_sk.update_layout(margin=dict(l=10, r=10, t=20, b=10))
                style_plotly_dark(fig_sk)
                st.plotly_chart(fig_sk, width="stretch")
            else:
                st.info("Configure your Target Role and skills in Module 1 to chart skill coverage.")

    with c_right:
        with st.container(border=True):
            st.subheader("Course Attendance Overview")
            if not df_courses.empty:
                fig_att = px.bar(
                    df_courses,
                    x="code",
                    y="attendance_pct",
                    range_y=[0, 105],
                    color="attendance_pct",
                    color_continuous_scale=[ELECTRIC_PURPLE, NEON_CYAN],
                    height=340,
                )
                fig_att.update_layout(margin=dict(l=10, r=10, t=20, b=10), coloraxis_showscale=False)
                style_plotly_dark(fig_att)
                st.plotly_chart(fig_att, width="stretch")
            else:
                st.info("No courses enrolled yet. Add courses in Module 1 to track attendance analytics.")

    md_report = _build_markdown_report()
    json_payload = json.dumps(
        {
            "generated_at": datetime.now().isoformat(),
            "student": {
                "name": profile.get("name"),
                "student_id": profile.get("student_id"),
                "major": profile.get("major"),
                "gpa": profile.get("gpa"),
                "target_role": target_role,
            },
            "readiness_kpis": metrics,
            "skill_gaps": gaps["rows"] if gaps else [],
            "courses": profile.get("courses", []),
            "quiz_history": st.session_state["quiz_state"].get("history", []),
        },
        indent=2,
    )
    csv_bytes = df_gaps.to_csv(index=False).encode("utf-8")

    with st.container(border=True):
        st.subheader("Download Exportable Reports")
        d1, d2, d3 = st.columns(3)
        if d1.download_button(
            "Download Markdown Report (.md)",
            data=md_report.encode("utf-8"),
            file_name="smart_campus_hub_report.md",
            mime="text/markdown",
            type="primary",
            width="stretch",
        ):
            log_activity("Analytics Reports", "Exported Markdown analytics report", "Downloaded")

        if d2.download_button(
            "Download Analytics JSON (.json)",
            data=json_payload.encode("utf-8"),
            file_name="smart_campus_hub_analytics.json",
            mime="application/json",
            width="stretch",
        ):
            log_activity("Analytics Reports", "Exported JSON telemetry snapshot", "Downloaded")

        if d3.download_button(
            "Download Skill Gap Dataset (.csv)",
            data=csv_bytes,
            file_name="skill_gap_analytics.csv",
            mime="text/csv",
            width="stretch",
        ):
            log_activity("Analytics Reports", "Exported Skill Gap CSV dataset", "Downloaded")

    with st.expander("Preview Markdown Executive Report", expanded=False):
        st.markdown(md_report)
