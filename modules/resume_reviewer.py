"""Module 16: Skills-Based AI Resume Reviewer."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.ai_engine import review_resume
from core.knowledge_base import TARGET_ROLES
from core.state_manager import log_activity, save_current_user_state


def render() -> None:
    """Analyze resume text against target roles via NLP TF-IDF, skill extraction, and Ollama."""
    st.header("16. Skills-Based AI Resume Reviewer")
    st.caption(
        "Evaluates your resume against industry role skill taxonomies, quantified impact heuristics, "
        "and TF-IDF semantic similarity — with optional Ollama bullet-rewrite coaching."
    )

    profile = st.session_state["student_profile"]
    ai_config = st.session_state["ai_config"]
    resume_state = st.session_state["resume_review"]

    roles = list(TARGET_ROLES.keys())
    cur_role = profile.get("target_role", "")
    default_idx = roles.index(cur_role) if cur_role in roles else 0

    col_input, col_results = st.columns([1.05, 1.15])

    with col_input:
        with st.container(border=True):
            target_role = st.selectbox("Target Role for Evaluation", roles, index=default_idx)
            uploaded = st.file_uploader("Upload Plaintext / Markdown Resume (optional)", type=["txt", "md"])
            if uploaded is not None:
                try:
                    decoded = uploaded.read().decode("utf-8", errors="ignore")
                    if decoded.strip():
                        resume_state["resume_text"] = decoded
                        save_current_user_state()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Could not read uploaded file: {exc}")

            resume_text = st.text_area(
                "Resume Content",
                value=resume_state.get("resume_text", ""),
                placeholder="Paste your resume text here (skills, projects, experience, metrics)...",
                height=320,
            )
            resume_state["resume_text"] = resume_text

            if st.button("Analyze Resume", type="primary", width="stretch"):
                if not resume_text.strip():
                    st.warning("Please paste or upload your resume text before running analysis.")
                else:
                    with st.spinner("Running NLP skill extraction & role alignment..."):
                        result = review_resume(resume_text, target_role, profile["skills"], ai_config)
                        resume_state["last_analysis"] = result
                        log_activity(
                            "AI Resume Reviewer",
                            f"Analyzed resume for {target_role}",
                            f"{result['overall_score']}/100",
                        )

    with col_results:
        analysis = resume_state.get("last_analysis")
        if analysis is None:
            with st.container(border=True):
                st.subheader("Resume Diagnostics")
                st.info(
                    "No resume analyzed yet. Paste or upload your resume on the left "
                    "and click **Analyze Resume** to generate skill coverage and rewrite insights."
                )
            return

        with st.container(border=True):
            st.caption(f"Evaluated by: **{analysis['backend_used']}**")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Overall Score", f"{analysis['overall_score']}/100")
            m2.metric("Role Skill Match", f"{analysis['skill_match_pct']}%")
            m3.metric("NLP Similarity", f"{analysis['nlp_similarity_pct']}%")
            m4.metric("Quant Metrics", analysis["quantified_metrics_count"])

            st.progress(min(1.0, analysis["overall_score"] / 100.0), text="Resume-to-Role Alignment")

            st.markdown(f"**Matched Target Skills ({len(analysis['matched_target_skills'])}):** " + (
                ", ".join(analysis["matched_target_skills"]) or "None detected"
            ))
            st.markdown(f"**Missing Target Skills ({len(analysis['missing_target_skills'])}):** " + (
                ", ".join(analysis["missing_target_skills"]) or "None — full coverage!"
            ))
            st.markdown(f"**Action Verbs Detected:** {', '.join(analysis['action_verbs_found']) or 'Add stronger engineering action verbs'}")

        with st.container(border=True):
            st.subheader("AI Coaching & Rewrite Recommendations")
            st.markdown(analysis["ai_rewrite_advice"])

            new_skills = [s for s in analysis["detected_skills"] if s not in profile["skills"]]
            if new_skills:
                if st.button(f"Sync {len(new_skills)} Resume Skill(s) to Student Profile", width="stretch"):
                    for sk in new_skills:
                        profile["skills"][sk] = 3
                    st.session_state["roadmap_cache"] = None
                    log_activity("AI Resume Reviewer", f"Synced {len(new_skills)} skills from resume to profile", "Synced")
                    st.toast("Detected resume skills added to your Student Profile!")
                    st.rerun()

        if analysis["detected_skills"]:
            with st.expander("All Detected Skills in Resume"):
                st.dataframe(
                    pd.DataFrame({"Detected Canonical Skill": analysis["detected_skills"]}),
                    hide_index=True,
                    width="stretch",
                )
