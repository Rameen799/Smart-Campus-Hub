# Smart Campus Hub

A modular, pure-Python academic and career intelligence platform built with **Streamlit** featuring a modern dark-mode SaaS aesthetic (`#0E1117` / `#161B22` slate surfaces with Cyan `#00F5D4` and Electric Purple `#8B5CF6` neon accents), collapsible categorized sidebar navigation, unified `st.session_state` synchronization, and a hybrid **Ollama + scikit-learn TF-IDF NLP & Rule-Based AI Engine**.

## Architecture

```text
Smart Campus Hub/
├── .streamlit/
│   └── config.toml                # Dark-mode Streamlit theme & server configuration
├── app.py                         # Main Streamlit entrypoint, collapsible sidebar & overview
├── requirements.txt
├── core/
│   ├── knowledge_base.py          # Canonical skills, roles, projects, quizzes, campus IoT presets
│   ├── state_manager.py           # Unified session_state initialization, KPIs, JSON backup/restore
│   ├── ui_theme.py                # Dark SaaS card/button CSS & Plotly neon dark chart helper
│   └── ai_engine.py               # Hybrid AI: Ollama HTTP client + TF-IDF cosine & rule fallback
├── modules/                       # 16 cleanly separated functional modules
│   ├── student_profile.py         # 1. Student Profile Management
│   ├── career_roadmap.py          # 2. AI Career Roadmap Generator
│   ├── skill_gap_analyzer.py      # 3. Skill Gap Analyzer
│   ├── project_suggester.py       # 4. Interactive Project Suggester
│   ├── ambient_iot_sensors.py     # 5. Simulated Ambient IoT Sensors
│   ├── light_sound_optimizer.py   # 6. Ambient Light and Sound Optimizer
│   ├── daily_study_planner.py     # 7. Daily Study Planner
│   ├── progress_tracker.py        # 8. Real-time Progress Tracker
│   ├── resource_vault.py          # 9. Resource Vault
│   ├── mock_interviewer.py        # 10. AI Mock Interviewer
│   ├── study_lounge.py            # 11. Collaborative Study Lounge
│   ├── focus_timer.py             # 12. Focus Timer (Pomodoro)
│   ├── attendance_simulator.py    # 13. Automated Attendance Simulator
│   ├── quiz_builder.py            # 14. Personalized Quiz Builder
│   ├── analytics_reports.py       # 15. Exportable Analytics Reports
│   └── resume_reviewer.py         # 16. Skills-Based AI Resume Reviewer
└── tests/
    └── test_core_and_modules.py
```

## Hybrid AI Engine (Zero-Crash Design)

1. **Local LLM Integration (Ollama):** Connect to any running local Ollama instance (`http://localhost:11434`) from the sidebar **AI Engine** panel to probe available models and enrich roadmaps, project pitches, mock interview coaching, quiz generation, ergonomic tips, and resume bullet rewrites.
2. **Offline NLP + Rule Fallback:** When Ollama is unavailable or disabled, every intelligent module runs deterministically on `scikit-learn` TF-IDF cosine similarity, skill-alias extraction, ergonomic heuristics, and curated templates with zero crashes.

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```
