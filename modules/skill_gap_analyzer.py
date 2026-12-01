"""Module 3: Skill Gap Analyzer."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.ai_engine import analyze_skill_gaps
from core.knowledge_base import TARGET_ROLES
from core.state_manager import log_activity
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def render() -> None:
    """Compare saved student skill matrix against target industry roles with visual diagnostics."""
    st.header("3. Skill Gap Analyzer")
    st.caption(
        "Quantitative and NLP-driven comparison of your saved skill proficiencies "
        "against industry role benchmarks."
    )

    profile = st.session_state["student_profile"]
    roles = [""] + list(TARGET_ROLES.keys())
    default_idx = roles.index(profile["target_role"]) if profile["target_role"] in roles else 0

    selected_role = st.selectbox(
        "Benchmark Against Role",
        roles,
        index=default_idx,
        format_func=lambda x: x if x else "Select a Role to Benchmark...",
    )

    if not selected_role:
        st.info(
            "Select a role above (or configure your Target Role and skills in **1. Student Profile Management**) "
            "to analyze your skill gaps."
        )
        return

    if not profile["skills"]:
        st.warning(
            "Your Skills Inventory is currently empty. Add your skills in **1. Student Profile Management** "
            "to measure your actual role coverage."
        )

    analysis = analyze_skill_gaps(profile["skills"], selected_role)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Coverage", f"{analysis['overall_coverage_pct']}%")
    c2.metric("TF-IDF Semantic Alignment", f"{analysis['nlp_alignment_pct']}%")
    c3.metric("Critical Gaps (Gap >= 2)", len(analysis["critical_gaps"]))
    c4.metric("Skills On Target", len(analysis["strengths"]))

    df_gaps = pd.DataFrame(analysis["rows"])

    col_chart, col_table = st.columns([1.05, 1.15])
    with col_chart:
        with st.container(border=True):
            st.subheader("Current vs. Target Proficiency")
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    name="Your Level",
                    x=df_gaps["Skill"],
                    y=df_gaps["Current Level"],
                    marker_color=NEON_CYAN,
                )
            )
            fig.add_trace(
                go.Bar(
                    name="Target Level",
                    x=df_gaps["Skill"],
                    y=df_gaps["Target Level"],
                    marker_color=ELECTRIC_PURPLE,
                )
            )
            fig.update_layout(
                barmode="group",
                yaxis=dict(range=[0, 5.2], title="Proficiency (0–5)"),
                xaxis=dict(tickangle=-35),
                height=420,
                margin=dict(l=15, r=15, t=20, b=80),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            )
            style_plotly_dark(fig)
            st.plotly_chart(fig, width="stretch")

    with col_table:
        with st.container(border=True):
            st.subheader("Prioritized Gap Breakdown")
            st.dataframe(
                df_gaps,
                hide_index=True,
                width="stretch",
                column_config={
                    "Coverage %": st.column_config.ProgressColumn(
                        "Coverage %",
                        format="%.1f%%",
                        min_value=0,
                        max_value=100,
                    ),
                    "Gap": st.column_config.NumberColumn("Gap", format="%d lvl"),
                },
            )

    with st.container(border=True):
        st.subheader("Actionable Upskilling Dispatch")
        col_info, col_act = st.columns([2.5, 1.0])
        if analysis["critical_gaps"] or analysis["moderate_gaps"]:
            top_focus = analysis["critical_gaps"] + analysis["moderate_gaps"]
            col_info.write(
                f"**Priority upskilling queue:** {', '.join(top_focus[:5])}. "
                "Push focused practice blocks directly into your Daily Study Planner."
            )
            if col_act.button("Create Study Tasks for Top Gaps", type="primary", width="stretch"):
                today = datetime.now().strftime("%Y-%m-%d")
                existing_titles = {t["title"] for t in st.session_state["study_planner"]}
                added = 0
                for sk in top_focus[:3]:
                    title = f"Upskill practice: {sk}"
                    if title not in existing_titles:
                        st.session_state["study_planner"].append(
                            {
                                "id": f"gap-{len(st.session_state['study_planner'])+1}",
                                "title": title,
                                "course": f"Skill Gap — {selected_role}",
                                "priority": "High" if sk in analysis["critical_gaps"] else "Medium",
                                "duration_min": 45,
                                "time_block": "17:00 - 17:45",
                                "completed": False,
                                "date": today,
                            }
                        )
                        added += 1
                if added:
                    log_activity("Skill Gap Analyzer", f"Created {added} gap-closing tasks for {selected_role}", f"+{added} Tasks")
                    st.toast(f"Added {added} gap-closing study task(s)!")
                else:
                    st.toast("Top gap tasks are already in your Study Planner.")
        else:
            col_info.success(f"You meet or exceed every benchmark skill for {selected_role}!")
