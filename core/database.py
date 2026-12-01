"""SQLite3 persistence and SHA-256 authentication backend for Smart Campus Hub."""

from __future__ import annotations

import hashlib
import hmac
import json
import pathlib
import re
import secrets
import sqlite3
from datetime import datetime
from typing import Any

DEFAULT_DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "campus_hub.db"


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _get_connection(db_path: pathlib.Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: pathlib.Path | str = DEFAULT_DB_PATH) -> None:
    """Create database tables if they do not exist. Never inserts mock or seed data."""
    with _get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                login_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS user_profiles (
                username TEXT PRIMARY KEY,
                student_id TEXT NOT NULL DEFAULT '',
                major TEXT NOT NULL DEFAULT '',
                academic_year TEXT NOT NULL DEFAULT '',
                gpa REAL NOT NULL DEFAULT 0.0,
                target_role TEXT NOT NULL DEFAULT '',
                weekly_study_goal_hours REAL NOT NULL DEFAULT 0.0,
                bio TEXT NOT NULL DEFAULT '',
                skills_json TEXT NOT NULL DEFAULT '{}',
                projects_json TEXT NOT NULL DEFAULT '[]',
                courses_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_workspace_data (
                username TEXT PRIMARY KEY,
                planner_tasks_json TEXT NOT NULL DEFAULT '[]',
                focus_timer_json TEXT NOT NULL DEFAULT '{}',
                quiz_state_json TEXT NOT NULL DEFAULT '{}',
                resume_review_json TEXT NOT NULL DEFAULT '{}',
                resources_json TEXT NOT NULL DEFAULT '[]',
                saved_projects_json TEXT NOT NULL DEFAULT '[]',
                iot_state_json TEXT NOT NULL DEFAULT '{}',
                optimizer_state_json TEXT NOT NULL DEFAULT '{}',
                study_lounge_json TEXT NOT NULL DEFAULT '{}',
                mock_interview_json TEXT NOT NULL DEFAULT '{}',
                activity_log_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
            );
            """
        )


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using SHA-256 via hashlib with a per-user cryptographic salt."""
    use_salt = salt or secrets.token_hex(16)
    digest = hashlib.sha256(f"{use_salt}:{password}".encode("utf-8")).hexdigest()
    return f"{use_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored salted SHA-256 hash."""
    if "$" not in stored_hash:
        expected = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(expected, stored_hash)
    salt, expected_digest = stored_hash.split("$", 1)
    candidate = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(candidate, expected_digest)


def create_user(
    full_name: str,
    username: str,
    password: str,
    db_path: pathlib.Path | str = DEFAULT_DB_PATH,
) -> tuple[bool, str]:
    """Register a new user account with empty profile and workspace tables."""
    init_db(db_path)
    clean_name = full_name.strip()
    clean_user = username.strip().lower()

    if len(clean_name) < 2:
        return False, "Please enter your full name (at least 2 characters)."
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", clean_user):
        return False, "Username must be 3–32 characters using letters, numbers, `.`, `_`, or `-`."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."

    now = _now_iso()
    pw_hash = hash_password(password)

    try:
        with _get_connection(db_path) as conn:
            existing = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (clean_user,)
            ).fetchone()
            if existing:
                return False, f"Username '{clean_user}' is already registered."

            conn.execute(
                """
                INSERT INTO users (username, full_name, password_hash, login_count, created_at, last_login_at)
                VALUES (?, ?, ?, 0, ?, NULL)
                """,
                (clean_user, clean_name, pw_hash, now),
            )
            conn.execute(
                """
                INSERT INTO user_profiles (
                    username, student_id, major, academic_year, gpa, target_role,
                    weekly_study_goal_hours, bio, skills_json, projects_json, courses_json, updated_at
                )
                VALUES (?, '', '', '', 0.0, '', 0.0, '', '{}', '[]', '[]', ?)
                """,
                (clean_user, now),
            )
            conn.execute(
                """
                INSERT INTO user_workspace_data (
                    username, planner_tasks_json, focus_timer_json, quiz_state_json,
                    resume_review_json, resources_json, saved_projects_json,
                    iot_state_json, optimizer_state_json, study_lounge_json,
                    mock_interview_json, activity_log_json, updated_at
                )
                VALUES (?, '[]', '{}', '{}', '{}', '[]', '[]', '{}', '{}', '{}', '{}', '[]', ?)
                """,
                (clean_user, now),
            )
        return True, "Account created successfully."
    except sqlite3.Error as exc:
        return False, f"Database error: {exc}"


def authenticate_user(
    username: str,
    password: str,
    db_path: pathlib.Path | str = DEFAULT_DB_PATH,
) -> tuple[bool, dict[str, Any] | str]:
    """Authenticate credentials against SQLite and increment login count."""
    init_db(db_path)
    clean_user = username.strip().lower()
    if not clean_user or not password:
        return False, "Please enter both username and password."

    with _get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT username, full_name, password_hash, login_count FROM users WHERE username = ?",
            (clean_user,),
        ).fetchone()
        if row is None or not verify_password(password, row["password_hash"]):
            return False, "Invalid username or password."

        new_count = int(row["login_count"]) + 1
        now = _now_iso()
        conn.execute(
            "UPDATE users SET login_count = ?, last_login_at = ? WHERE username = ?",
            (new_count, now, clean_user),
        )
        return True, {
            "username": row["username"],
            "full_name": row["full_name"],
            "login_count": new_count,
            "is_first_login": new_count == 1,
        }


def load_user_data(
    username: str,
    db_path: pathlib.Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Load persisted profile and workspace JSON blobs for a given username."""
    init_db(db_path)
    clean_user = username.strip().lower()
    with _get_connection(db_path) as conn:
        user_row = conn.execute(
            "SELECT username, full_name, login_count FROM users WHERE username = ?",
            (clean_user,),
        ).fetchone()
        if user_row is None:
            return None

        prof_row = conn.execute(
            "SELECT * FROM user_profiles WHERE username = ?",
            (clean_user,),
        ).fetchone()
        ws_row = conn.execute(
            "SELECT * FROM user_workspace_data WHERE username = ?",
            (clean_user,),
        ).fetchone()

        def _loads(raw: str | None, fallback: Any) -> Any:
            if not raw:
                return fallback
            try:
                parsed = json.loads(raw)
                return parsed if parsed is not None else fallback
            except json.JSONDecodeError:
                return fallback

        profile = {
            "name": user_row["full_name"],
            "student_id": prof_row["student_id"] if prof_row else "",
            "major": prof_row["major"] if prof_row else "",
            "academic_year": prof_row["academic_year"] if prof_row else "",
            "gpa": float(prof_row["gpa"]) if prof_row else 0.0,
            "target_role": prof_row["target_role"] if prof_row else "",
            "weekly_study_goal_hours": float(prof_row["weekly_study_goal_hours"]) if prof_row else 0.0,
            "bio": prof_row["bio"] if prof_row else "",
            "skills": _loads(prof_row["skills_json"] if prof_row else None, {}),
            "projects": _loads(prof_row["projects_json"] if prof_row else None, []),
            "courses": _loads(prof_row["courses_json"] if prof_row else None, []),
        }

        workspace = {
            "study_planner": _loads(ws_row["planner_tasks_json"] if ws_row else None, []),
            "focus_timer": _loads(ws_row["focus_timer_json"] if ws_row else None, {}),
            "quiz_state": _loads(ws_row["quiz_state_json"] if ws_row else None, {}),
            "resume_review": _loads(ws_row["resume_review_json"] if ws_row else None, {}),
            "resources": _loads(ws_row["resources_json"] if ws_row else None, []),
            "saved_projects": _loads(ws_row["saved_projects_json"] if ws_row else None, []),
            "iot_state": _loads(ws_row["iot_state_json"] if ws_row else None, {}),
            "optimizer_state": _loads(ws_row["optimizer_state_json"] if ws_row else None, {}),
            "study_lounge": _loads(ws_row["study_lounge_json"] if ws_row else None, {}),
            "mock_interview": _loads(ws_row["mock_interview_json"] if ws_row else None, {}),
            "activity_log": _loads(ws_row["activity_log_json"] if ws_row else None, []),
        }
        return {
            "user": {
                "username": user_row["username"],
                "full_name": user_row["full_name"],
                "login_count": int(user_row["login_count"]),
            },
            "profile": profile,
            "workspace": workspace,
        }


def save_user_data(
    username: str,
    profile: dict[str, Any],
    workspace: dict[str, Any],
    db_path: pathlib.Path | str = DEFAULT_DB_PATH,
) -> None:
    """Persist a user's profile, skills, attendance/courses, planner tasks, and module data."""
    init_db(db_path)
    clean_user = username.strip().lower()
    now = _now_iso()

    with _get_connection(db_path) as conn:
        if profile.get("name"):
            conn.execute(
                "UPDATE users SET full_name = ? WHERE username = ?",
                (str(profile["name"]).strip(), clean_user),
            )

        conn.execute(
            """
            INSERT INTO user_profiles (
                username, student_id, major, academic_year, gpa, target_role,
                weekly_study_goal_hours, bio, skills_json, projects_json, courses_json, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                student_id = excluded.student_id,
                major = excluded.major,
                academic_year = excluded.academic_year,
                gpa = excluded.gpa,
                target_role = excluded.target_role,
                weekly_study_goal_hours = excluded.weekly_study_goal_hours,
                bio = excluded.bio,
                skills_json = excluded.skills_json,
                projects_json = excluded.projects_json,
                courses_json = excluded.courses_json,
                updated_at = excluded.updated_at
            """,
            (
                clean_user,
                str(profile.get("student_id", "")),
                str(profile.get("major", "")),
                str(profile.get("academic_year", "")),
                float(profile.get("gpa", 0.0) or 0.0),
                str(profile.get("target_role", "")),
                float(profile.get("weekly_study_goal_hours", 0.0) or 0.0),
                str(profile.get("bio", "")),
                json.dumps(profile.get("skills", {})),
                json.dumps(profile.get("projects", [])),
                json.dumps(profile.get("courses", [])),
                now,
            ),
        )

        conn.execute(
            """
            INSERT INTO user_workspace_data (
                username, planner_tasks_json, focus_timer_json, quiz_state_json,
                resume_review_json, resources_json, saved_projects_json,
                iot_state_json, optimizer_state_json, study_lounge_json,
                mock_interview_json, activity_log_json, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                planner_tasks_json = excluded.planner_tasks_json,
                focus_timer_json = excluded.focus_timer_json,
                quiz_state_json = excluded.quiz_state_json,
                resume_review_json = excluded.resume_review_json,
                resources_json = excluded.resources_json,
                saved_projects_json = excluded.saved_projects_json,
                iot_state_json = excluded.iot_state_json,
                optimizer_state_json = excluded.optimizer_state_json,
                study_lounge_json = excluded.study_lounge_json,
                mock_interview_json = excluded.mock_interview_json,
                activity_log_json = excluded.activity_log_json,
                updated_at = excluded.updated_at
            """,
            (
                clean_user,
                json.dumps(workspace.get("study_planner", [])),
                json.dumps(workspace.get("focus_timer", {})),
                json.dumps(workspace.get("quiz_state", {})),
                json.dumps(workspace.get("resume_review", {})),
                json.dumps(workspace.get("resources", [])),
                json.dumps(workspace.get("saved_projects", [])),
                json.dumps(workspace.get("iot_state", {})),
                json.dumps(workspace.get("optimizer_state", {})),
                json.dumps(workspace.get("study_lounge", {})),
                json.dumps(workspace.get("mock_interview", {})),
                json.dumps(workspace.get("activity_log", [])),
                now,
            ),
        )
