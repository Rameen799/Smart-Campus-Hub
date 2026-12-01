"""Module 10: AI Mock Interviewer."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.ai_engine import evaluate_interview_answer
from core.knowledge_base import TARGET_ROLES
from core.state_manager import log_activity, save_current_user_state


def render() -> None:
    """Render an interactive chat-based AI Mock Interviewer with live rubric evaluation."""
    st.header("10. AI Mock Interviewer")
    st.caption(
        "Conduct realistic role-specific mock interviews with real-time concept scoring, "
        "STAR-format coaching, and Ollama or Local NLP rubric feedback."
    )

    profile = st.session_state["student_profile"]
    ai_config = st.session_state["ai_config"]
    interview = st.session_state["mock_interview"]
    roles = list(TARGET_ROLES.keys())
    cur_role = interview.get("role") or profile.get("target_role") or roles[0]
    role_idx = roles.index(cur_role) if cur_role in roles else 0

    with st.container(border=True):
        c1, c2, c3 = st.columns([2.0, 1.0, 1.0])
        selected_role = c1.selectbox("Interview Role", roles, index=role_idx)
        questions = TARGET_ROLES[selected_role]["interview_questions"]

        if c2.button("Start / Restart Session", type="primary", width="stretch"):
            interview["role"] = selected_role
            interview["active"] = True
            interview["question_idx"] = 0
            interview["evaluations"] = []
            first_q = questions[0]
            candidate_name = profile.get("name") or "Candidate"
            interview["messages"] = [
                {
                    "role": "assistant",
                    "content": (
                        f"Welcome to your **{selected_role}** mock interview, {candidate_name}! "
                        f"We have {len(questions)} questions.\n\n"
                        f"**Question 1 ({first_q['category']}):** {first_q['question']}"
                    ),
                }
            ]
            log_activity("AI Mock Interviewer", f"Started {selected_role} mock interview", "Session Start")
            st.rerun()

        evals = interview.get("evaluations", [])
        avg_score = (
            round(sum(e["score"] for e in evals) / len(evals), 1)
            if evals
            else 0.0
        )
        c3.metric("Session Avg Score", f"{avg_score}/100" if evals else "—")

    if not interview.get("active"):
        st.info("Select a role and click **Start / Restart Session** above to begin your interactive interview.")
        return

    for msg in interview.get("messages", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    q_idx = int(interview.get("question_idx", 0))
    if q_idx < len(questions):
        user_reply = st.chat_input("Type your interview answer here (include concrete examples & trade-offs)...")
        if user_reply:
            interview["messages"].append({"role": "user", "content": user_reply})
            current_q = questions[q_idx]
            eval_res = evaluate_interview_answer(selected_role, current_q, user_reply, ai_config)
            interview["evaluations"].append(
                {
                    "Question #": q_idx + 1,
                    "Category": current_q["category"],
                    "score": eval_res["score"],
                    "Concepts Hit": f"{len(eval_res['hit_keywords'])}/{len(current_q['keywords'])}",
                }
            )
            next_idx = q_idx + 1
            interview["question_idx"] = next_idx

            if next_idx < len(questions):
                next_q = questions[next_idx]
                reply_md = (
                    f"**Evaluation ({eval_res['backend_used']}):**\n\n{eval_res['feedback']}\n\n---\n"
                    f"**Question {next_idx + 1} ({next_q['category']}):** {next_q['question']}"
                )
            else:
                final_avg = round(
                    sum(e["score"] for e in interview["evaluations"]) / len(interview["evaluations"]), 1
                )
                reply_md = (
                    f"**Evaluation ({eval_res['backend_used']}):**\n\n{eval_res['feedback']}\n\n---\n"
                    f"**Interview Complete!** Your overall mock interview score for **{selected_role}** is "
                    f"**{final_avg}/100**. Review your rubric breakdown below or restart to practice again."
                )
                log_activity("AI Mock Interviewer", f"Completed {selected_role} interview", f"{final_avg}/100")

            interview["messages"].append({"role": "assistant", "content": reply_md})
            save_current_user_state()
            st.rerun()
    else:
        st.success("All interview questions completed!")

    if interview.get("evaluations"):
        with st.container(border=True):
            st.subheader("Live Interview Rubric Scorecard")
            st.dataframe(pd.DataFrame(interview["evaluations"]), hide_index=True, width="stretch")
