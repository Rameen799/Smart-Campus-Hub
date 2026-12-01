"""Automated verification suite for Smart Campus Hub."""

from __future__ import annotations

import importlib
import pathlib
import unittest

from streamlit.testing.v1 import AppTest

import app as campus_app
from core import ai_engine, knowledge_base, state_manager
from modules import attendance_simulator

ROOT = pathlib.Path(__file__).resolve().parent.parent

EXPECTED_MODULE_NAMES = [
    "modules.student_profile",
    "modules.career_roadmap",
    "modules.skill_gap_analyzer",
    "modules.project_suggester",
    "modules.ambient_iot_sensors",
    "modules.light_sound_optimizer",
    "modules.daily_study_planner",
    "modules.progress_tracker",
    "modules.resource_vault",
    "modules.mock_interviewer",
    "modules.study_lounge",
    "modules.focus_timer",
    "modules.attendance_simulator",
    "modules.quiz_builder",
    "modules.analytics_reports",
    "modules.resume_reviewer",
]


class TestSmartCampusHub(unittest.TestCase):
    """Verify module modularity, dark SaaS theme config, AI fallback reliability, and state math."""

    def test_all_sixteen_modules_import_and_have_render(self) -> None:
        self.assertEqual(len(EXPECTED_MODULE_NAMES), 16)
        for mod_name in EXPECTED_MODULE_NAMES:
            mod = importlib.import_module(mod_name)
            self.assertTrue(callable(getattr(mod, "render", None)), f"{mod_name} missing render()")

    def test_dark_theme_config_and_styling_present(self) -> None:
        cfg = ROOT / ".streamlit" / "config.toml"
        self.assertTrue(cfg.exists())
        text = cfg.read_text(encoding="utf-8")
        self.assertIn('base = "dark"', text)
        self.assertIn("#0E1117", text)
        self.assertIn("#161B22", text)
        self.assertIn("#00F5D4", text)

        ui_theme_text = (ROOT / "core" / "ui_theme.py").read_text(encoding="utf-8")
        self.assertIn("#00F5D4", ui_theme_text)
        self.assertIn("#8B5CF6", ui_theme_text)
        self.assertIn("rgba(139, 92, 246, 0.3)", ui_theme_text)

    def test_ai_engine_offline_fallbacks(self) -> None:
        offline_cfg = {
            "mode_preference": "Force Local NLP Fallback",
            "ollama_available": False,
            "ollama_url": "http://localhost:11434",
            "ollama_model": "llama3.2",
        }
        profile = state_manager._build_default_state()["student_profile"]
        role = "AI / ML Engineer"

        gap = ai_engine.analyze_skill_gaps(profile["skills"], role)
        self.assertIn("overall_coverage_pct", gap)
        self.assertGreater(len(gap["rows"]), 0)

        roadmap = ai_engine.generate_career_roadmap(profile, role, offline_cfg)
        self.assertEqual(len(roadmap["phases"]), 4)
        self.assertIn("Local NLP", roadmap["backend_used"])

        projects, pitch, _ = ai_engine.suggest_projects(
            profile["skills"], role, difficulty="All", interest_query="campus energy", ai_config=offline_cfg
        )
        self.assertGreater(len(projects), 0)
        self.assertIsNotNone(pitch)

        q = knowledge_base.TARGET_ROLES[role]["interview_questions"][0]
        iv = ai_engine.evaluate_interview_answer(role, q, "I use sklearn Pipeline with cross-validation split to avoid leakage.", offline_cfg)
        self.assertGreaterEqual(iv["score"], 15.0)

        quiz, _ = ai_engine.generate_personalized_quiz("Machine Learning & NLP", "All", 3, offline_cfg)
        self.assertEqual(len(quiz), 3)

        resume_res = ai_engine.review_resume("Python scikit-learn SQL FastAPI built automated API reducing latency by 40%", role, profile["skills"], offline_cfg)
        self.assertIn("Python", resume_res["detected_skills"])
        self.assertGreater(resume_res["overall_score"], 0.0)

        opt = ai_engine.recommend_environment_optimization(
            {"lux": 300, "noise_db": 58, "co2_ppm": 1100, "temp_c": 25.0},
            "Deep Coding & Focus",
            offline_cfg,
        )
        self.assertGreaterEqual(len(opt["alerts"]), 2)

    def test_comfort_and_attendance_math(self) -> None:
        optimal = state_manager.compute_comfort_score(22.0, 45.0, 600.0, 420.0, 35.0)
        poor = state_manager.compute_comfort_score(27.0, 70.0, 1400.0, 150.0, 68.0)
        self.assertGreater(optimal, poor)

        needed = attendance_simulator._classes_needed_for_target(12, 20, 75.0)
        self.assertEqual(needed, 12)  # (12+12)/(20+12) = 24/32 = 75%
        skips = attendance_simulator._safe_skips_available(18, 20, 75.0)
        self.assertEqual(skips, 4)  # 18/(20+4) = 75%

    def test_streamlit_apptest_all_modules_render_cleanly(self) -> None:
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15)
        at.run()
        self.assertEqual(len(at.exception), 0, f"Overview raised: {at.exception}")
        self.assertEqual(len(at.sidebar.radio), 0, "Sidebar should not use long radio list")

        for label, _, _, _ in campus_app.MODULE_REGISTRY:
            btn_key = campus_app._nav_button_key(label)
            at.sidebar.button(key=btn_key).click().run(timeout=15)
            self.assertEqual(len(at.exception), 0, f"{label} raised: {at.exception}")


if __name__ == "__main__":
    unittest.main()
