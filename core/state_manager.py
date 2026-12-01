"""Centralized reactive state management and SQLite synchronization for Smart Campus Hub.

Enforces strictly zero mock/pre-seeded user data on initialization. Every user starts
with an empty workspace until they enter and save their own data, which persists in
SQLite (`campus_hub.db`) tied to their authenticated username.
"""

from __future__ import annotations

import copy
import json
import pathlib
from datetime import datetime
from typing import Any

import numpy as np
import streamlit as st

from core.database import DEFAULT_DB_PATH, load_user_data, save_user_data
from core.knowledge_base import CAMPUS_SPACES, TARGET_ROLES


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def compute_comfort_score(
    temp_c: float,
    humidity_pct: float,
    co2_ppm: float,
    lux: float,
    noise_db: float,
) -> float:
    """Compute an ergonomic 0-100 study comfort score from ambient sensor readings."""
    score = 100.0
    score -= min(25.0, abs(temp_c - 22.0) * 5.0)
    score -= min(15.0, abs(humidity_pct - 45.0) * 0.6)
    if co2_ppm > 750:
        score -= min(30.0, (co2_ppm - 750) * 0.045)
    if lux < 300:
        score -= min(18.0, (300 - lux) * 0.08)
    elif lux > 600:
        score -= min(12.0, (lux - 600) * 0.04)
    if noise_db > 45:
        score -= min(25.0, (noise_db - 45) * 1.1)
    return round(float(np.clip(score, 5.0, 100.0)), 1)


def sample_initial_zone_reading(space_name: str) -> dict[str, Any]:
    """Create a single reading when a user explicitly selects/samples a campus zone."""
    base = CAMPUS_SPACES[space_name]
    temp = float(base["temp_c"])
    hum = float(base["humidity_pct"])
    co2 = float(base["co2_ppm"])
    lux = float(base["lux"])
    noise = float(base["noise_db"])
    occ = float(base["occupancy_pct"])
    return {
        "time": datetime.now().strftime("%H:%M:%S"),
        "space": space_name,
        "temp_c": temp,
        "humidity_pct": hum,
        "co2_ppm": co2,
        "lux": lux,
        "noise_db": noise,
        "occupancy_pct": occ,
        "comfort_score": compute_comfort_score(temp, hum, co2, lux, noise),
    }


def _build_empty_state(full_name: str = "") -> dict[str, Any]:
    """Return a completely empty workspace schema with zero mock data."""
    return {
        "auth": {
            "authenticated": False,
            "username": "",
            "full_name": full_name,
            "is_first_login": True,
        },
        "ai_config": {
            "mode_preference": "Auto (Ollama -> NLP Fallback)",
            "ollama_url": "http://localhost:11434",
            "ollama_model": "llama3.2",
            "ollama_available": False,
            "available_models": [],
            "last_checked": "Not checked yet",
            "active_backend": "Local NLP + Rule-Based Engine",
        },
        "student_profile": {
            "name": full_name,
            "student_id": "",
            "major": "",
            "academic_year": "",
            "gpa": 0.0,
            "target_role": "",
            "weekly_study_goal_hours": 0.0,
            "bio": "",
            "skills": {},
            "projects": [],
            "courses": [],
        },
        "roadmap_cache": None,
        "saved_projects": [],
        "iot_state": {
            "selected_space": "",
            "current": None,
            "history": [],
            "tick_count": 0,
        },
        "optimizer_state": {
            "configured": False,
            "study_mode": "Deep Coding & Focus",
            "lighting_kelvin": 0,
            "lighting_brightness_pct": 0,
            "soundscape": "",
            "sound_volume_pct": 0,
            "auto_adapt": False,
            "applied_count": 0,
        },
        "study_planner": [],
        "resources": [],
        "mock_interview": {
            "role": "",
            "active": False,
            "question_idx": 0,
            "messages": [],
            "evaluations": [],
        },
        "study_lounge": {
            "active_room_id": "",
            "joined_rooms": [],
            "messages": [],
            "shared_notes": [],
        },
        "focus_timer": {
            "work_min": 25,
            "break_min": 5,
            "phase": "Focus",
            "running": False,
            "remaining_sec": 25 * 60,
            "last_tick": None,
            "sessions_completed": 0,
            "total_focus_minutes": 0,
            "session_log": [],
        },
        "quiz_state": {
            "topic": "",
            "difficulty": "All",
            "questions": [],
            "answers": {},
            "submitted": False,
            "history": [],
        },
        "resume_review": {
            "resume_text": "",
            "last_analysis": None,
        },
        "activity_log": [],
    }


def init_session_state() -> None:
    """Ensure all required keys exist in `st.session_state` with empty defaults."""
    defaults = _build_empty_state()
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _merge_dict(defaults: dict[str, Any], saved: dict[str, Any] | None) -> dict[str, Any]:
    merged = copy.deepcopy(defaults)
    if isinstance(saved, dict):
        for k, v in saved.items():
            if v is not None:
                merged[k] = v
    return merged


def load_authenticated_user_state(
    username: str,
    full_name: str,
    is_first_login: bool,
    db_path: pathlib.Path | str = DEFAULT_DB_PATH,
) -> None:
    """Load persisted SQLite user data into `st.session_state` upon authentication."""
    empty = _build_empty_state(full_name=full_name)
    record = load_user_data(username, db_path=db_path)

    st.session_state["auth"] = {
        "authenticated": True,
        "username": username.strip().lower(),
        "full_name": full_name,
        "is_first_login": is_first_login,
    }
    st.session_state["active_module"] = "0. Campus Hub Overview"
    st.session_state["roadmap_cache"] = None

    if record is None:
        for key, val in empty.items():
            if key not in ("auth", "ai_config"):
                st.session_state[key] = val
        return

    prof = _merge_dict(empty["student_profile"], record.get("profile"))
    if not prof.get("name"):
        prof["name"] = full_name
    st.session_state["student_profile"] = prof

    ws = record.get("workspace", {})
    for list_key in ("study_planner", "resources", "saved_projects", "activity_log"):
        val = ws.get(list_key)
        st.session_state[list_key] = val if isinstance(val, list) else []

    for dict_key in (
        "focus_timer",
        "quiz_state",
        "resume_review",
        "iot_state",
        "optimizer_state",
        "study_lounge",
        "mock_interview",
    ):
        st.session_state[dict_key] = _merge_dict(empty[dict_key], ws.get(dict_key))


def save_current_user_state(db_path: pathlib.Path | str = DEFAULT_DB_PATH) -> None:
    """Persist the authenticated user's profile and workspace state to SQLite."""
    auth = st.session_state.get("auth", {})
    if not auth.get("authenticated") or not auth.get("username"):
        return

    workspace_payload = {
        "study_planner": st.session_state.get("study_planner", []),
        "focus_timer": st.session_state.get("focus_timer", {}),
        "quiz_state": st.session_state.get("quiz_state", {}),
        "resume_review": st.session_state.get("resume_review", {}),
        "resources": st.session_state.get("resources", []),
        "saved_projects": st.session_state.get("saved_projects", []),
        "iot_state": st.session_state.get("iot_state", {}),
        "optimizer_state": st.session_state.get("optimizer_state", {}),
        "study_lounge": st.session_state.get("study_lounge", {}),
        "mock_interview": st.session_state.get("mock_interview", {}),
        "activity_log": st.session_state.get("activity_log", []),
    }
    save_user_data(
        username=auth["username"],
        profile=st.session_state.get("student_profile", {}),
        workspace=workspace_payload,
        db_path=db_path,
    )


def logout_user(ss) -> None:
    """Sign out the current user and clear sensitive workspace state from session."""
    empty = _build_empty_state()
    for key, value in empty.items():
        st.session_state[key] = value
    st.session_state["active_module"] = "0. Campus Hub Overview"


def reset_all_state(db_path: pathlib.Path | str = DEFAULT_DB_PATH) -> None:
    """Clear the authenticated user's saved workspace back to an empty state."""
    auth = copy.deepcopy(st.session_state.get("auth", {}))
    full_name = auth.get("full_name", "")
    empty = _build_empty_state(full_name=full_name)
    for key, value in empty.items():
        if key != "auth":
            st.session_state[key] = value
    st.session_state["auth"] = auth
    save_current_user_state(db_path=db_path)


def log_activity(module: str, event: str, impact: str = "Updated") -> None:
    """Prepend an activity record and persist current user state to SQLite."""
    init_session_state()
    entry = {
        "timestamp": _now_str(),
        "module": module,
        "event": event,
        "impact": impact,
    }
    st.session_state["activity_log"].insert(0, entry)
    st.session_state["activity_log"] = st.session_state["activity_log"][:50]
    save_current_user_state()


def export_state_json() -> str:
    """Serialize current user workspace state into formatted JSON."""
    init_session_state()
    exportable_keys = [
        "student_profile",
        "saved_projects",
        "optimizer_state",
        "study_planner",
        "resources",
        "study_lounge",
        "focus_timer",
        "quiz_state",
        "resume_review",
        "iot_state",
        "activity_log",
    ]
    payload = {k: st.session_state[k] for k in exportable_keys if k in st.session_state}
    payload["exported_at"] = _now_str()
    return json.dumps(payload, indent=2)


def import_state_json(raw_json: str) -> tuple[bool, str]:
    """Validate and restore workspace state from an exported JSON payload, then persist."""
    try:
        data = json.loads(raw_json)
        if not isinstance(data, dict) or "student_profile" not in data:
            return False, "Invalid backup file: missing `student_profile` key."
        for key in [
            "student_profile",
            "saved_projects",
            "optimizer_state",
            "study_planner",
            "resources",
            "study_lounge",
            "focus_timer",
            "quiz_state",
            "resume_review",
            "iot_state",
            "activity_log",
        ]:
            if key in data:
                st.session_state[key] = data[key]
        st.session_state["roadmap_cache"] = None
        log_activity("System", "Restored workspace state from JSON backup", "Imported")
        return True, "Workspace state restored and saved."
    except Exception as exc:  # noqa: BLE001
        return False, f"Failed to parse JSON: {exc}"


def compute_overall_readiness() -> dict[str, Any]:
    """Aggregate live user metrics. Returns 0.0 values when no user data has been saved."""
    init_session_state()
    profile = st.session_state["student_profile"]
    target_role = profile.get("target_role", "")
    user_skills: dict[str, int] = profile.get("skills", {})

    # 1. Skill readiness (0.0 until user configures target_role AND skills)
    if target_role in TARGET_ROLES and user_skills:
        req_skills: dict[str, int] = TARGET_ROLES[target_role]["required_skills"]
        ratios = [
            min(1.0, user_skills.get(skill, 0) / max(1, req_lvl))
            for skill, req_lvl in req_skills.items()
        ]
        skill_readiness = round(sum(ratios) / len(ratios) * 100.0, 1) if ratios else 0.0
    else:
        skill_readiness = 0.0

    # 2. Study planner completion
    tasks = st.session_state.get("study_planner", [])
    completed_tasks = sum(1 for t in tasks if t.get("completed"))
    total_tasks = len(tasks)
    planner_pct = round((completed_tasks / total_tasks * 100.0) if total_tasks else 0.0, 1)

    # 3. Attendance health (0.0 until user adds courses)
    courses = profile.get("courses", [])
    if courses:
        att_rates = [
            (c["attended"] / c["total_classes"] * 100.0) if c.get("total_classes", 0) > 0 else 0.0
            for c in courses
        ]
        avg_attendance = round(sum(att_rates) / len(att_rates), 1)
        at_risk_courses = sum(
            1
            for c in courses
            if c.get("total_classes", 0) > 0 and (c["attended"] / c["total_classes"] * 100.0) < c["target_pct"]
        )
    else:
        avg_attendance = 0.0
        at_risk_courses = 0

    # 4. Quiz performance
    quiz_hist = st.session_state.get("quiz_state", {}).get("history", [])
    avg_quiz = round(sum(q["pct"] for q in quiz_hist) / len(quiz_hist), 1) if quiz_hist else 0.0

    # 5. Focus metrics
    focus = st.session_state.get("focus_timer", {})
    focus_minutes = int(focus.get("total_focus_minutes", 0))
    focus_sessions = int(focus.get("sessions_completed", 0))

    # 6. IoT comfort (0.0 until user samples a study zone)
    iot_current = st.session_state.get("iot_state", {}).get("current")
    comfort_score = float(iot_current.get("comfort_score", 0.0)) if isinstance(iot_current, dict) else 0.0

    # Composite readiness index strictly reflects actual saved user metrics (0.0 when empty)
    composite = round(
        0.35 * skill_readiness
        + 0.20 * avg_attendance
        + 0.20 * avg_quiz
        + 0.15 * planner_pct
        + 0.10 * comfort_score,
        1,
    )

    return {
        "target_role": target_role or "Not Configured",
        "skill_readiness_pct": skill_readiness,
        "planner_completion_pct": planner_pct,
        "completed_tasks": completed_tasks,
        "total_tasks": total_tasks,
        "avg_attendance_pct": avg_attendance,
        "at_risk_courses": at_risk_courses,
        "avg_quiz_pct": avg_quiz,
        "quizzes_taken": len(quiz_hist),
        "focus_minutes": focus_minutes,
        "focus_sessions": focus_sessions,
        "comfort_score": comfort_score,
        "composite_index": composite,
    }
