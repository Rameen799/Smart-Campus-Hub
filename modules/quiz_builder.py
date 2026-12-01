"""Module 14: Personalized Quiz Builder."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from core.ai_engine import generate_personalized_quiz
from core.knowledge_base import QUIZ_BANK
from core.state_manager import log_activity, save_current_user_state


def render() -> None:
    """Render an adaptive Personalized Quiz Builder with auto-grading and SQLite score tracking."""
    st.header("14. Personalized Quiz Builder")
    st.caption(
        "Generate adaptive technical quizzes via Ollama or the Local Curated Question Bank "
        "with instant explanations and persistent score tracking."
    )

    quiz = st.session_state["quiz_state"]
    ai_config = st.session_state["ai_config"]
    topics = list(QUIZ_BANK.keys())
    cur_topic = quiz.get("topic", "")
    topic_idx = topics.index(cur_topic) if cur_topic in topics else 0

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.8, 1.0, 0.9, 1.1])
        topic = c1.selectbox("Quiz Topic", topics, index=topic_idx)
        difficulty = c2.selectbox("Difficulty", ["All", "Beginner", "Intermediate", "Advanced"])
        num_q = c3.number_input("Questions", 1, 5, 3)
        if c4.button("Generate Quiz", type="primary", width="stretch"):
            with st.spinner("Building personalized quiz..."):
                qs, backend = generate_personalized_quiz(topic, difficulty, int(num_q), ai_config)
                quiz["topic"] = topic
                quiz["difficulty"] = difficulty
                quiz["questions"] = qs
                quiz["answers"] = {}
                quiz["submitted"] = False
                quiz["backend"] = backend
                log_activity("Quiz Builder", f"Generated {len(qs)}-question quiz on {topic}", "Quiz Ready")
                st.rerun()

    questions = quiz.get("questions", [])
    if not questions:
        st.info("Select a topic and click **Generate Quiz** to begin a knowledge check.")
    else:
        st.caption(f"Topic: **{quiz['topic']}** | Source: **{quiz.get('backend', 'Local Question Bank')}**")
        with st.form("active_quiz_form"):
            selected_answers: dict[int, int] = {}
            for idx, q in enumerate(questions):
                with st.container(border=True):
                    st.markdown(f"**Q{idx + 1} ({q.get('difficulty', 'Standard')}):** {q['question']}")
                    opts = q["options"]
                    prev = quiz["answers"].get(str(idx), 0)
                    choice = st.radio(
                        f"Select answer for Q{idx + 1}",
                        range(len(opts)),
                        index=prev if isinstance(prev, int) and prev < len(opts) else 0,
                        format_func=lambda i, o=opts: o[i],
                        key=f"quiz_q_{idx}",
                        label_visibility="collapsed",
                    )
                    selected_answers[idx] = choice

            submitted = st.form_submit_button("Submit & Grade Quiz", type="primary")
            if submitted:
                quiz["answers"] = {str(k): v for k, v in selected_answers.items()}
                quiz["submitted"] = True
                correct = sum(1 for i, q in enumerate(questions) if selected_answers.get(i) == q["answer_index"])
                pct = round(correct / max(1, len(questions)) * 100.0, 1)
                quiz["history"].append(
                    {
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "topic": quiz["topic"],
                        "score": correct,
                        "total": len(questions),
                        "pct": pct,
                    }
                )
                save_current_user_state()
                log_activity("Quiz Builder", f"Scored {correct}/{len(questions)} ({pct}%) on {quiz['topic']}", f"{pct}%")
                st.toast(f"Quiz graded: {correct}/{len(questions)} ({pct}%)")
                st.rerun()

        if quiz.get("submitted"):
            correct_count = 0
            for idx, q in enumerate(questions):
                user_ans = quiz["answers"].get(str(idx))
                is_right = user_ans == q["answer_index"]
                if is_right:
                    correct_count += 1
                    st.success(f"**Q{idx + 1} Correct!** {q['explanation']}")
                else:
                    correct_opt = q["options"][q["answer_index"]]
                    st.error(f"**Q{idx + 1} Incorrect.** Correct answer: *{correct_opt}*. {q['explanation']}")
            pct = round(correct_count / max(1, len(questions)) * 100.0, 1)
            st.metric("Final Quiz Score", f"{correct_count}/{len(questions)} ({pct}%)")

    with st.container(border=True):
        st.subheader("Quiz Performance History")
        if quiz["history"]:
            st.dataframe(pd.DataFrame(quiz["history"][::-1]), hide_index=True, width="stretch")
        else:
            st.info("No completed quizzes yet.")
