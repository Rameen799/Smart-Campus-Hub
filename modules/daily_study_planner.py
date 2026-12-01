"""Module 7: Daily Study Planner."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from core.state_manager import log_activity


def render() -> None:
    """Render an interactive Daily Study Planner linked to student courses and SQLite persistence."""
    st.header("7. Daily Study Planner")
    st.caption(
        "Schedule focused study blocks across your enrolled courses, career roadmap milestones, "
        "and skill-gap tasks. Completion rates persist to your account and update Progress Tracker live."
    )

    tasks: list[dict] = st.session_state["study_planner"]
    profile = st.session_state["student_profile"]
    courses = [f"{c['code']} — {c['name']}" for c in profile["courses"]] + [
        f"Career Roadmap — {profile['target_role']}" if profile.get("target_role") else "Career Roadmap",
        "Portfolio Capstone",
        "General Study",
    ]

    total_min = sum(int(t["duration_min"]) for t in tasks)
    done_tasks = [t for t in tasks if t["completed"]]
    done_min = sum(int(t["duration_min"]) for t in done_tasks)
    completion_pct = round((len(done_tasks) / len(tasks) * 100.0) if tasks else 0.0, 1)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Planned Tasks", len(tasks))
    m2.metric("Completed", f"{len(done_tasks)}/{len(tasks)}")
    m3.metric("Completion Rate", f"{completion_pct}%")
    m4.metric("Planned / Done Time", f"{done_min}/{total_min} min")

    st.progress(min(1.0, completion_pct / 100.0), text=f"Daily Execution Progress: {completion_pct}%")

    col_list, col_add = st.columns([1.45, 1.0])

    with col_list:
        with st.container(border=True):
            f1, f2 = st.columns(2)
            status_filter = f1.selectbox("Filter Status", ["All", "Pending Only", "Completed Only"])
            priority_filter = f2.selectbox("Filter Priority", ["All", "High", "Medium", "Low"])

            if not tasks:
                st.info("No study tasks saved yet. Use the form on the right to schedule your first study block.")
            else:
                visible_indices = []
                for idx, task in enumerate(tasks):
                    if status_filter == "Pending Only" and task["completed"]:
                        continue
                    if status_filter == "Completed Only" and not task["completed"]:
                        continue
                    if priority_filter != "All" and task["priority"] != priority_filter:
                        continue
                    visible_indices.append(idx)

                if not visible_indices:
                    st.info("No tasks match the current filters.")
                else:
                    for idx in visible_indices:
                        task = tasks[idx]
                        with st.container(border=True):
                            tc1, tc2, tc3 = st.columns([0.5, 3.2, 0.8])
                            checked = tc1.checkbox(
                                "Done",
                                value=bool(task["completed"]),
                                key=f"planner_chk_{task['id']}_{idx}",
                                label_visibility="collapsed",
                            )
                            if checked != task["completed"]:
                                task["completed"] = checked
                                state_word = "Completed" if checked else "Reopened"
                                log_activity("Daily Study Planner", f"{state_word}: {task['title']}", f"{task['duration_min']}m")
                                st.rerun()

                            title_md = f"~~{task['title']}~~" if task["completed"] else f"**{task['title']}**"
                            tc2.markdown(title_md)
                            tc2.caption(f"{task['course']} | {task['time_block']} | {task['duration_min']} min | Priority: {task['priority']}")
                            if tc3.button("Delete", key=f"del_task_{task['id']}_{idx}"):
                                removed = tasks.pop(idx)
                                log_activity("Daily Study Planner", f"Removed task: {removed['title']}", "Deleted")
                                st.rerun()

    with col_add:
        with st.container(border=True):
            st.subheader("Schedule New Study Block")
            with st.form("add_study_task_form"):
                t_title = st.text_input("Task Title", placeholder="e.g., Implement unit tests for API routes")
                t_course = st.selectbox("Course / Track", courses)
                p_col1, p_col2 = st.columns(2)
                t_priority = p_col1.selectbox("Priority", ["High", "Medium", "Low"])
                t_duration = p_col2.number_input("Duration (min)", 15, 180, 45, step=15)
                t_block = st.text_input("Time Block", placeholder="e.g., 15:00 - 15:45")
                if st.form_submit_button("Add to Daily Plan", type="primary", width="stretch"):
                    if t_title.strip():
                        tasks.append(
                            {
                                "id": f"task-{len(tasks)+1}-{datetime.now().strftime('%H%M%S')}",
                                "title": t_title.strip(),
                                "course": t_course,
                                "priority": t_priority,
                                "duration_min": int(t_duration),
                                "time_block": t_block.strip() or "Flexible",
                                "completed": False,
                                "date": datetime.now().strftime("%Y-%m-%d"),
                            }
                        )
                        log_activity("Daily Study Planner", f"Scheduled: {t_title.strip()}", f"+{int(t_duration)}m")
                        st.toast("Study task saved!")
                        st.rerun()

        with st.container(border=True):
            st.subheader("Time Allocation by Priority")
            if tasks:
                df_t = pd.DataFrame(tasks)
                summary = df_t.groupby("priority", as_index=False)["duration_min"].sum()
                st.dataframe(summary, hide_index=True, width="stretch")
            else:
                st.caption("Time allocation summary will appear once tasks are added.")
