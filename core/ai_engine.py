"""Hybrid AI Engine for Smart Campus Hub.

Supports localized LLMs via Ollama's HTTP API with an automatic, zero-crash
scikit-learn TF-IDF NLP and rule-based recommendation fallback across all
intelligent modules.
"""

from __future__ import annotations

import json
import re
from typing import Any

import numpy as np
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.knowledge_base import (
    ALL_SKILLS,
    PROJECT_CATALOG,
    QUIZ_BANK,
    SKILL_ALIASES,
    TARGET_ROLES,
)


def probe_ollama(base_url: str = "http://localhost:11434", timeout: float = 1.5) -> tuple[bool, list[str], str]:
    """Check if a local Ollama daemon is reachable and return installed model names."""
    url = base_url.rstrip("/")
    try:
        resp = requests.get(f"{url}/api/tags", timeout=timeout)
        if resp.status_code == 200:
            payload = resp.json()
            models = [m.get("name", "") for m in payload.get("models", []) if m.get("name")]
            return True, models, f"Connected ({len(models)} local model(s) found)"
        return False, [], f"HTTP {resp.status_code} from Ollama"
    except requests.RequestException:
        return False, [], "Ollama unreachable (using Local NLP + Rule-Based Engine)"


def query_ollama(
    prompt: str,
    system_prompt: str = "",
    base_url: str = "http://localhost:11434",
    model: str = "llama3.2",
    timeout: float = 20.0,
) -> tuple[str | None, bool]:
    """Send a single-turn generation request to Ollama; returns (text, success)."""
    url = base_url.rstrip("/")
    try:
        response = requests.post(
            f"{url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "system": system_prompt,
                "stream": False,
                "options": {"temperature": 0.4, "num_predict": 450},
            },
            timeout=timeout,
        )
        if response.status_code == 200:
            text = response.json().get("response", "").strip()
            if text:
                return text, True
        return None, False
    except requests.RequestException:
        return None, False


def _should_use_ollama(ai_config: dict[str, Any] | None) -> bool:
    if not ai_config:
        return False
    pref = ai_config.get("mode_preference", "Auto (Ollama -> NLP Fallback)")
    if pref == "Force Local NLP Fallback":
        return False
    return bool(ai_config.get("ollama_available", False))


def tfidf_similarity(text_a: str, text_b: str) -> float:
    """Compute bounded [0, 1] TF-IDF cosine similarity between two strings."""
    if not text_a.strip() or not text_b.strip():
        return 0.0
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        matrix = vec.fit_transform([text_a, text_b])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(float(np.clip(sim, 0.0, 1.0)), 4)
    except ValueError:
        return 0.0


def extract_skills_from_text(text: str) -> list[str]:
    """Identify canonical skills present in freeform text using SKILL_ALIASES."""
    lowered = text.lower()
    matched: list[str] = []
    for canonical in ALL_SKILLS:
        aliases = SKILL_ALIASES.get(canonical, [canonical.lower()])
        candidates = {canonical.lower(), *aliases}
        for alias in candidates:
            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
            if re.search(pattern, lowered):
                matched.append(canonical)
                break
    return matched


def analyze_skill_gaps(
    user_skills: dict[str, int],
    target_role: str,
) -> dict[str, Any]:
    """Compare student skill levels against a target role using weighted gap scoring + TF-IDF."""
    role_data = TARGET_ROLES.get(target_role, next(iter(TARGET_ROLES.values())))
    req_skills: dict[str, int] = role_data["required_skills"]

    rows: list[dict[str, Any]] = []
    critical_gaps: list[str] = []
    moderate_gaps: list[str] = []
    strengths: list[str] = []

    for skill, target_lvl in req_skills.items():
        current_lvl = int(user_skills.get(skill, 0))
        gap = max(0, target_lvl - current_lvl)
        coverage_pct = round(min(1.0, current_lvl / max(1, target_lvl)) * 100.0, 1)
        if gap >= 2:
            priority = "Critical"
            critical_gaps.append(skill)
        elif gap == 1:
            priority = "Moderate"
            moderate_gaps.append(skill)
        else:
            priority = "On Target"
            strengths.append(skill)

        rows.append(
            {
                "Skill": skill,
                "Current Level": current_lvl,
                "Target Level": target_lvl,
                "Gap": gap,
                "Coverage %": coverage_pct,
                "Priority": priority,
            }
        )

    rows.sort(key=lambda r: (-r["Gap"], r["Coverage %"], r["Skill"]))

    # NLP semantic alignment between student's skill profile and role description/trends
    user_doc = " ".join(
        f"{s} " * max(1, lvl) for s, lvl in user_skills.items() if lvl > 0
    )
    role_doc = (
        f"{target_role} {role_data['description']} "
        + " ".join(req_skills.keys())
        + " "
        + " ".join(role_data.get("trending_topics", []))
    )
    nlp_similarity_pct = round(tfidf_similarity(user_doc, role_doc) * 100.0, 1)
    overall_coverage = round(
        sum(r["Coverage %"] for r in rows) / max(1, len(rows)), 1
    )

    return {
        "target_role": target_role,
        "rows": rows,
        "overall_coverage_pct": overall_coverage,
        "nlp_alignment_pct": nlp_similarity_pct,
        "critical_gaps": critical_gaps,
        "moderate_gaps": moderate_gaps,
        "strengths": strengths,
        "market_demand_score": role_data["market_demand_score"],
    }


def generate_career_roadmap(
    profile: dict[str, Any],
    target_role: str,
    ai_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate a personalized 4-phase career roadmap from profile, projects, and market trends."""
    role_data = TARGET_ROLES.get(target_role, next(iter(TARGET_ROLES.values())))
    gap_info = analyze_skill_gaps(profile.get("skills", {}), target_role)
    projects = profile.get("projects", [])
    critical = gap_info["critical_gaps"]
    moderate = gap_info["moderate_gaps"]
    strengths = gap_info["strengths"]

    # Deterministic, personalized 4-phase roadmap skeleton
    phase_1_skills = critical[:3] if critical else list(role_data["required_skills"].keys())[:2]
    phase_2_skills = (critical[3:] + moderate[:3]) or list(role_data["required_skills"].keys())[2:5]
    phase_3_topics = role_data.get("trending_topics", [])[:3]

    phases = [
        {
            "phase": "Phase 1: Core Foundations & Critical Gap Closure",
            "timeline": "Weeks 1–4",
            "focus_skills": phase_1_skills,
            "milestones": [
                f"Raise {', '.join(phase_1_skills)} to target level through daily deliberate practice.",
                "Complete 2 targeted quizzes in the Personalized Quiz Builder (aim >= 80%).",
                "Document foundational notes inside the Resource Vault.",
            ],
        },
        {
            "phase": "Phase 2: Applied Engineering & Portfolio Build",
            "timeline": "Weeks 5–9",
            "focus_skills": phase_2_skills,
            "milestones": [
                f"Build a capstone project aligned with {target_role} using the Interactive Project Suggester.",
                "Add automated unit tests and clean modular architecture to your repository.",
                f"Leverage existing strengths ({', '.join(strengths[:3]) or 'Python'}) to accelerate delivery.",
            ],
        },
        {
            "phase": "Phase 3: Market Trends & Production Readiness",
            "timeline": "Weeks 10–13",
            "focus_skills": ["System Design", "Technical Documentation", "Git & Version Control"],
            "milestones": [
                f"Explore market frontier: {t}" for t in phase_3_topics
            ],
        },
        {
            "phase": "Phase 4: Resume Calibration & Interview Mastery",
            "timeline": "Weeks 14–16",
            "focus_skills": ["Technical Communication", "Problem Solving"],
            "milestones": [
                "Run your updated resume through the Skills-Based AI Resume Reviewer (target >= 80% match).",
                "Complete 3 full rounds in the AI Mock Interviewer across technical and behavioral prompts.",
                "Export an Analytics Report to showcase quantified learning velocity.",
            ],
        },
    ]

    backend_used = "Local NLP + Rule-Based Engine"
    narrative = (
        f"Based on {profile.get('name', 'Student')}'s current skill coverage of "
        f"{gap_info['overall_coverage_pct']}% and {len(projects)} portfolio project(s), "
        f"the fastest route to {target_role} ({role_data['growth_outlook']}) prioritizes "
        f"{', '.join(critical[:3]) if critical else 'advanced system design and applied portfolio depth'}."
    )

    if _should_use_ollama(ai_config):
        prompt = (
            f"Student: {profile.get('name')}, Major: {profile.get('major')}, GPA: {profile.get('gpa')}.\n"
            f"Target Role: {target_role} (Market trends: {', '.join(role_data['trending_topics'])}).\n"
            f"Current Strengths: {', '.join(strengths)}.\n"
            f"Critical Skill Gaps: {', '.join(critical)}.\n"
            f"Existing Projects: {', '.join(p['title'] for p in projects)}.\n"
            "Write a concise 3-4 sentence personalized strategic career coaching summary."
        )
        ollama_resp, ok = query_ollama(
            prompt,
            system_prompt="You are an expert technical career mentor for university STEM students.",
            base_url=ai_config.get("ollama_url", "http://localhost:11434"),
            model=ai_config.get("ollama_model", "llama3.2"),
        )
        if ok and ollama_resp:
            narrative = ollama_resp
            backend_used = f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"

    return {
        "target_role": target_role,
        "backend_used": backend_used,
        "narrative": narrative,
        "coverage_pct": gap_info["overall_coverage_pct"],
        "nlp_alignment_pct": gap_info["nlp_alignment_pct"],
        "market_demand_score": role_data["market_demand_score"],
        "growth_outlook": role_data["growth_outlook"],
        "median_entry_salary": role_data["median_entry_salary"],
        "trending_topics": role_data["trending_topics"],
        "phases": phases,
    }


def suggest_projects(
    user_skills: dict[str, int],
    target_role: str,
    difficulty: str = "All",
    interest_query: str = "",
    ai_config: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], str | None, str]:
    """Rank project templates by skill gap impact & NLP similarity; optionally craft custom idea."""
    gap_info = analyze_skill_gaps(user_skills, target_role)
    gap_set = set(gap_info["critical_gaps"] + gap_info["moderate_gaps"])

    user_context = (
        f"{target_role} {interest_query} "
        + " ".join(s for s, lvl in user_skills.items() if lvl >= 2)
    )

    scored: list[dict[str, Any]] = []
    for proj in PROJECT_CATALOG:
        if difficulty != "All" and proj["difficulty"] != difficulty:
            continue
        proj_skills = set(proj["skills"])
        gap_overlap = len(proj_skills & gap_set)
        known_overlap = len(proj_skills & {s for s, l in user_skills.items() if l >= 2})
        role_bonus = 20.0 if target_role in proj["target_roles"] else 0.0
        proj_doc = f"{proj['title']} {proj['summary']} {' '.join(proj['skills'])}"
        sim_score = tfidf_similarity(user_context, proj_doc) * 40.0
        fit_score = round(min(99.0, 25.0 + role_bonus + gap_overlap * 10.0 + known_overlap * 4.0 + sim_score), 1)
        scored.append(
            {
                **proj,
                "fit_score": fit_score,
                "closes_gaps": sorted(proj_skills & gap_set),
            }
        )

    scored.sort(key=lambda p: -p["fit_score"])

    backend_used = "Local NLP + Rule-Based Engine"
    custom_pitch: str | None = None

    if interest_query.strip():
        if _should_use_ollama(ai_config):
            prompt = (
                f"Create 1 concise portfolio project pitch for a student targeting {target_role} "
                f"interested in '{interest_query}'. Their skill gaps are {', '.join(gap_set) or 'advanced architecture'}. "
                "Include Title, 2-sentence Scope, and 3 Deliverables."
            )
            resp, ok = query_ollama(
                prompt,
                system_prompt="You are a senior engineering mentor.",
                base_url=ai_config.get("ollama_url", "http://localhost:11434"),
                model=ai_config.get("ollama_model", "llama3.2"),
            )
            if ok and resp:
                custom_pitch = resp
                backend_used = f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"

        if custom_pitch is None:
            focus_skills = list(gap_set)[:3] or ["Python", "Unit Testing & QA", "Data Visualization"]
            custom_pitch = (
                f"**Custom Idea — {interest_query.strip().title()} Copilot ({target_role})**\n\n"
                f"- **Scope:** Design a modular Python application focused on *{interest_query.strip()}* "
                f"that directly strengthens your high-priority skills ({', '.join(focus_skills)}).\n"
                f"- **Deliverables:** (1) Clean core service + unit tests, (2) Interactive Streamlit UI with state persistence, "
                f"(3) Quantified benchmark report comparing baseline vs. improved pipeline."
            )

    return scored, custom_pitch, backend_used


def evaluate_interview_answer(
    role: str,
    question_obj: dict[str, Any],
    answer_text: str,
    ai_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Score a mock interview response via concept coverage, TF-IDF alignment, and optional Ollama."""
    keywords: list[str] = question_obj.get("keywords", [])
    lower_ans = answer_text.lower()
    hit_keywords = [kw for kw in keywords if kw in lower_ans]
    kw_ratio = len(hit_keywords) / max(1, len(keywords))

    word_count = len(answer_text.split())
    depth_score = min(1.0, word_count / 55.0)
    semantic_sim = tfidf_similarity(
        answer_text,
        f"{question_obj['question']} {' '.join(keywords)}",
    )

    numeric_score = round(
        float(np.clip((0.50 * kw_ratio + 0.25 * depth_score + 0.25 * min(1.0, semantic_sim * 2.2)) * 100.0, 15.0, 98.0)),
        1,
    )

    missing_kw = [kw for kw in keywords if kw not in hit_keywords]
    feedback = (
        f"**Score: {numeric_score}/100** | Concept Hits: {len(hit_keywords)}/{len(keywords)}\n\n"
        f"- **Covered concepts:** {', '.join(hit_keywords) if hit_keywords else 'None explicitly detected'}\n"
        f"- **Strengthen by mentioning:** {', '.join(missing_kw[:4]) if missing_kw else 'Great conceptual coverage!'}\n"
        f"- **Clarity tip:** {'Good depth.' if word_count >= 35 else 'Expand with a concrete example, trade-off, and measurable result (STAR format).'}"
    )
    backend_used = "Local NLP + Rubric Scorer"

    if _should_use_ollama(ai_config):
        prompt = (
            f"Role: {role}\nQuestion: {question_obj['question']}\n"
            f"Candidate Answer: {answer_text}\n"
            f"Key concepts expected: {', '.join(keywords)}.\n"
            "Give concise, constructive 3-bullet feedback (Strength, Gap, Concrete Improvement)."
        )
        resp, ok = query_ollama(
            prompt,
            system_prompt="You are a rigorous yet supportive technical interviewer.",
            base_url=ai_config.get("ollama_url", "http://localhost:11434"),
            model=ai_config.get("ollama_model", "llama3.2"),
        )
        if ok and resp:
            feedback = f"**Score: {numeric_score}/100**\n\n{resp}"
            backend_used = f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"

    return {
        "score": numeric_score,
        "hit_keywords": hit_keywords,
        "missing_keywords": missing_kw,
        "feedback": feedback,
        "backend_used": backend_used,
    }


def generate_personalized_quiz(
    topic: str,
    difficulty: str = "All",
    num_questions: int = 3,
    ai_config: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    """Return a list of quiz questions from Ollama (JSON-validated) or curated QUIZ_BANK."""
    backend_used = "Local Curated Question Bank"
    if _should_use_ollama(ai_config):
        prompt = (
            f"Generate {num_questions} multiple-choice questions on '{topic}' at difficulty '{difficulty}'. "
            "Return ONLY a valid JSON array of objects, each with keys: "
            '"question" (str), "difficulty" (str), "options" (list of 4 strings), '
            '"answer_index" (int 0-3), "explanation" (str).'
        )
        resp, ok = query_ollama(
            prompt,
            system_prompt="Return strict JSON only with no markdown fences.",
            base_url=ai_config.get("ollama_url", "http://localhost:11434"),
            model=ai_config.get("ollama_model", "llama3.2"),
        )
        if ok and resp:
            try:
                cleaned = re.sub(r"^```(?:json)?|```$", "", resp.strip(), flags=re.MULTILINE).strip()
                parsed = json.loads(cleaned)
                valid = [
                    q
                    for q in parsed
                    if isinstance(q, dict)
                    and isinstance(q.get("question"), str)
                    and isinstance(q.get("options"), list)
                    and len(q["options"]) == 4
                    and isinstance(q.get("answer_index"), int)
                    and 0 <= q["answer_index"] <= 3
                ]
                if valid:
                    return valid[:num_questions], f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"
            except (json.JSONDecodeError, TypeError, ValueError):
                pass

    pool = list(QUIZ_BANK.get(topic, next(iter(QUIZ_BANK.values()))))
    if difficulty != "All":
        filtered = [q for q in pool if q["difficulty"] == difficulty]
        if filtered:
            pool = filtered
    return pool[:num_questions], backend_used


def review_resume(
    resume_text: str,
    target_role: str,
    profile_skills: dict[str, int],
    ai_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Analyze resume text against target role skills, impact metrics, and TF-IDF similarity."""
    role_data = TARGET_ROLES.get(target_role, next(iter(TARGET_ROLES.values())))
    req_skills = list(role_data["required_skills"].keys())

    detected_skills = extract_skills_from_text(resume_text)
    matched_target_skills = [s for s in req_skills if s in detected_skills]
    missing_target_skills = [s for s in req_skills if s not in detected_skills]

    # Quantified impact & action-verb checks
    quant_matches = re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\s*(?:students|users|hours|ms|seconds|x|projects)\b", resume_text.lower())
    action_verbs = [
        "built", "designed", "implemented", "automated", "analyzed",
        "reduced", "improved", "deployed", "architected", "tested", "optimized",
    ]
    verbs_found = [v for v in action_verbs if re.search(rf"\b{v}\b", resume_text.lower())]

    role_corpus = (
        f"{target_role} {role_data['description']} "
        + " ".join(req_skills)
        + " "
        + " ".join(role_data.get("trending_topics", []))
    )
    nlp_sim = round(tfidf_similarity(resume_text, role_corpus) * 100.0, 1)
    skill_match_pct = round(len(matched_target_skills) / max(1, len(req_skills)) * 100.0, 1)
    impact_bonus = min(20.0, len(quant_matches) * 5.0 + len(verbs_found) * 1.5)
    overall_score = round(
        float(np.clip(0.55 * skill_match_pct + 0.25 * min(100.0, nlp_sim * 2.5) + impact_bonus, 10.0, 99.0)),
        1,
    )

    profile_only_skills = [s for s in profile_skills if s in req_skills and s not in detected_skills]

    suggestions: list[str] = []
    if missing_target_skills:
        suggestions.append(
            f"Incorporate missing target skills if practiced: {', '.join(missing_target_skills[:5])}."
        )
    if profile_only_skills:
        suggestions.append(
            f"You listed {', '.join(profile_only_skills[:4])} in your Student Profile, but they are absent from your resume text — add them!"
        )
    if len(quant_matches) < 2:
        suggestions.append(
            "Add quantified outcomes (e.g., latency %, dataset size, accuracy gain, or users served) to project bullets."
        )
    if len(verbs_found) < 3:
        suggestions.append(
            "Start project bullets with strong engineering action verbs (Architected, Automated, Benchmarked, Deployed)."
        )
    if not suggestions:
        suggestions.append("Strong alignment! Tailor your top summary line to mirror the role's trending stack.")

    backend_used = "Local NLP + Skill Taxonomy Matcher"
    ai_rewrite_advice = "\n".join(f"- {s}" for s in suggestions)

    if _should_use_ollama(ai_config):
        prompt = (
            f"Review this student resume for a {target_role} role.\n"
            f"Matched skills: {', '.join(matched_target_skills)}.\n"
            f"Missing role skills: {', '.join(missing_target_skills)}.\n"
            f"Resume:\n{resume_text[:1800]}\n\n"
            "Provide 3 concise, high-impact bullet rewrite recommendations."
        )
        resp, ok = query_ollama(
            prompt,
            system_prompt="You are a technical recruiter specializing in STEM early-career hiring.",
            base_url=ai_config.get("ollama_url", "http://localhost:11434"),
            model=ai_config.get("ollama_model", "llama3.2"),
        )
        if ok and resp:
            ai_rewrite_advice = resp
            backend_used = f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"

    return {
        "overall_score": overall_score,
        "skill_match_pct": skill_match_pct,
        "nlp_similarity_pct": nlp_sim,
        "detected_skills": detected_skills,
        "matched_target_skills": matched_target_skills,
        "missing_target_skills": missing_target_skills,
        "quantified_metrics_count": len(quant_matches),
        "action_verbs_found": verbs_found,
        "suggestions": suggestions,
        "ai_rewrite_advice": ai_rewrite_advice,
        "backend_used": backend_used,
    }


def recommend_environment_optimization(
    sensor_reading: dict[str, Any],
    study_mode: str,
    ai_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute optimal lighting, soundscape, and air-quality adjustments from live IoT telemetry."""
    mode_profiles = {
        "Deep Coding & Focus": {"kelvin": 4600, "lux_target": 450, "sound": "Brown Noise + Soft Rain", "vol": 30},
        "Exam & Problem Solving": {"kelvin": 5000, "lux_target": 500, "sound": "Binaural Alpha Focus (40Hz)", "vol": 25},
        "Creative Brainstorming": {"kelvin": 3500, "lux_target": 360, "sound": "Lo-Fi Acoustic Instrumental", "vol": 40},
        "Evening Reading & Wind-Down": {"kelvin": 2900, "lux_target": 280, "sound": "Warm Fireplace & Pink Noise", "vol": 22},
    }
    preset = mode_profiles.get(study_mode, mode_profiles["Deep Coding & Focus"])

    ambient_lux = float(sensor_reading.get("lux", 400.0))
    noise_db = float(sensor_reading.get("noise_db", 42.0))
    co2_ppm = float(sensor_reading.get("co2_ppm", 700.0))
    temp_c = float(sensor_reading.get("temp_c", 22.0))

    # Adjust desk lamp brightness % inversely to ambient daylight
    lux_deficit = preset["lux_target"] - ambient_lux
    recommended_brightness = int(np.clip(55 + lux_deficit * 0.15, 20, 100))

    # Adjust masking sound volume proportionally to ambient noise
    noise_excess = max(0.0, noise_db - 40.0)
    recommended_volume = int(np.clip(preset["vol"] + noise_excess * 1.4, 15, 75))

    alerts: list[str] = []
    if co2_ppm >= 1000:
        alerts.append(f"CO2 is elevated ({co2_ppm:.0f} ppm). Open ventilation or switch to a lower-occupancy wing.")
    if temp_c > 24.5:
        alerts.append(f"Temperature is warm ({temp_c:.1f}°C). Lower thermostat toward 21.5–22.5°C for sustained attention.")
    if noise_db > 55:
        alerts.append(f"Ambient noise is high ({noise_db:.1f} dBA). Enable active noise masking at {recommended_volume}%.")
    if not alerts:
        alerts.append("All environmental parameters are within optimal cognitive comfort ranges.")

    tip = alerts[0]
    backend_used = "Ergonomic Rule Engine"
    if _should_use_ollama(ai_config):
        prompt = (
            f"Room telemetry: Temp {temp_c}C, CO2 {co2_ppm}ppm, Light {ambient_lux}lux, Noise {noise_db}dBA. "
            f"Student mode: {study_mode}. Give 1 short actionable ergonomic recommendation."
        )
        resp, ok = query_ollama(
            prompt,
            system_prompt="You are a smart-building environmental ergonomics advisor.",
            base_url=ai_config.get("ollama_url", "http://localhost:11434"),
            model=ai_config.get("ollama_model", "llama3.2"),
        )
        if ok and resp:
            tip = resp
            backend_used = f"Ollama ({ai_config.get('ollama_model', 'llama3.2')})"

    return {
        "recommended_kelvin": preset["kelvin"],
        "recommended_brightness_pct": recommended_brightness,
        "recommended_soundscape": preset["sound"],
        "recommended_volume_pct": recommended_volume,
        "alerts": alerts,
        "ai_tip": tip,
        "backend_used": backend_used,
    }
