"""Module 12: Focus Timer (Pomodoro)."""

from __future__ import annotations

import time
from datetime import datetime

import pandas as pd
import streamlit as st

from core.state_manager import log_activity, save_current_user_state


def _complete_focus_block(label: str) -> None:
    timer = st.session_state["focus_timer"]
    if timer["phase"] == "Focus":
        mins = int(timer["work_min"])
        timer["sessions_completed"] = int(timer.get("sessions_completed", 0)) + 1
        timer["total_focus_minutes"] = int(timer.get("total_focus_minutes", 0)) + mins
        timer["session_log"].insert(
            0,
            {
                "time": datetime.now().strftime("%H:%M"),
                "label": label or "Deep Focus Block",
                "minutes": mins,
                "phase": "Focus",
            },
        )
        timer["phase"] = "Break"
        timer["remaining_sec"] = int(timer["break_min"]) * 60
        timer["running"] = False
        timer["last_tick"] = None
        log_activity("Focus Timer", f"Completed {mins}m Pomodoro ({label or 'Focus'})", f"+{mins}m")
    else:
        timer["phase"] = "Focus"
        timer["remaining_sec"] = int(timer["work_min"]) * 60
        timer["running"] = False
        timer["last_tick"] = None
        save_current_user_state()


def render() -> None:
    """Render a reactive Pomodoro Focus Timer integrated with Study Planner tasks."""
    st.header("12. Focus Timer (Pomodoro)")
    st.caption(
        "Structured deep-work intervals linked to your Daily Study Planner tasks "
        "and persisted to your account."
    )

    timer = st.session_state["focus_timer"]
    pending_tasks = [t["title"] for t in st.session_state["study_planner"] if not t["completed"]]
    task_options = pending_tasks + ["Custom Deep Work Block"]
    soundscape = st.session_state["optimizer_state"].get("soundscape") or "Not Configured"

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Current Phase", timer["phase"])
    m2.metric("Sessions Completed", timer["sessions_completed"])
    m3.metric("Total Focus Logged", f"{timer['total_focus_minutes']} min")
    m4.metric("Ambient Mode", soundscape[:18])

    col_timer, col_cfg = st.columns([1.2, 1.0])

    with col_timer:
        with st.container(border=True):
            selected_task = st.selectbox("Active Study Focus Target", task_options)
            custom_label = (
                st.text_input("Custom Focus Label", placeholder="e.g., Algorithm & Code Sprint")
                if selected_task == "Custom Deep Work Block"
                else selected_task
            )

            @st.fragment(run_every=1 if timer["running"] else None)
            def _countdown_view() -> None:
                if timer["running"]:
                    now = time.time()
                    last = timer.get("last_tick") or now
                    elapsed = int(max(0, now - last))
                    if elapsed >= 1:
                        timer["remaining_sec"] = max(0, int(timer["remaining_sec"]) - elapsed)
                        timer["last_tick"] = now
                    if timer["remaining_sec"] <= 0:
                        _complete_focus_block(custom_label)
                        st.toast("Pomodoro interval completed!")
                        st.rerun()

                total_sec = int(timer["work_min"] if timer["phase"] == "Focus" else timer["break_min"]) * 60
                rem = int(timer["remaining_sec"])
                mins, secs = divmod(rem, 60)
                st.metric(
                    f"{timer['phase']} Countdown",
                    f"{mins:02d}:{secs:02d}",
                    delta="Running" if timer["running"] else "Paused",
                )
                pct = 1.0 - (rem / max(1, total_sec))
                st.progress(min(1.0, max(0.0, pct)), text=f"{int(pct * 100)}% of {timer['phase']} block elapsed")

            _countdown_view()

            b1, b2, b3, b4 = st.columns(4)
            if b1.button("Start" if not timer["running"] else "Resume", type="primary", width="stretch", disabled=timer["running"]):
                timer["running"] = True
                timer["last_tick"] = time.time()
                st.rerun()
            if b2.button("Pause", width="stretch", disabled=not timer["running"]):
                timer["running"] = False
                timer["last_tick"] = None
                st.rerun()
            if b3.button("Reset", width="stretch"):
                timer["running"] = False
                timer["last_tick"] = None
                timer["remaining_sec"] = int(timer["work_min"] if timer["phase"] == "Focus" else timer["break_min"]) * 60
                st.rerun()
            if b4.button("Complete Now", width="stretch"):
                _complete_focus_block(custom_label)
                st.toast("Focus interval logged!")
                st.rerun()

    with col_cfg:
        with st.container(border=True):
            st.subheader("Interval Configuration")
            with st.form("pomodoro_settings_form"):
                work_m = st.slider("Focus Duration (minutes)", 10, 60, int(timer["work_min"]), step=5)
                break_m = st.slider("Break Duration (minutes)", 3, 20, int(timer["break_min"]), step=1)
                phase_choice = st.radio("Active Phase", ["Focus", "Break"], index=0 if timer["phase"] == "Focus" else 1, horizontal=True)
                if st.form_submit_button("Apply Timer Settings"):
                    timer["work_min"] = work_m
                    timer["break_min"] = break_m
                    timer["phase"] = phase_choice
                    timer["running"] = False
                    timer["last_tick"] = None
                    timer["remaining_sec"] = (work_m if phase_choice == "Focus" else break_m) * 60
                    save_current_user_state()
                    st.toast("Timer settings updated.")
                    st.rerun()

        with st.container(border=True):
            st.subheader("Completed Focus History")
            if timer["session_log"]:
                st.dataframe(pd.DataFrame(timer["session_log"][:8]), hide_index=True, width="stretch")
            else:
                st.info("No Pomodoro blocks completed yet.")
