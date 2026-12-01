"""Module 9: Resource Vault."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from core.ai_engine import tfidf_similarity
from core.knowledge_base import ALL_SKILLS, TARGET_ROLES
from core.state_manager import log_activity


def render() -> None:
    """Render searchable, NLP-ranked Resource Vault storing user-saved study materials."""
    st.header("9. Resource Vault")
    st.caption(
        "Your personal learning library ranked with TF-IDF relevance against your search query "
        "and target career role."
    )

    resources: list[dict] = st.session_state["resources"]
    profile = st.session_state["student_profile"]

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2.0, 1.2, 1.0, 1.0])
        search_q = c1.text_input("Semantic / Keyword Search", placeholder="e.g., tf-idf, ollama, docker, co2")
        formats = ["All"] + sorted({r["format"] for r in resources})
        fmt_filter = c2.selectbox("Format", formats)
        skills_present = ["All"] + sorted({r["skill"] for r in resources})
        skill_filter = c3.selectbox("Skill Tag", skills_present)
        bookmarked_only = c4.toggle("Bookmarked Only", value=False)

    filtered = []
    for r in resources:
        if fmt_filter != "All" and r["format"] != fmt_filter:
            continue
        if skill_filter != "All" and r["skill"] != skill_filter:
            continue
        if bookmarked_only and not r.get("bookmarked"):
            continue
        doc = f"{r['title']} {r['category']} {r['skill']} {r['role']} {r['summary']}"
        if search_q.strip():
            sim = tfidf_similarity(search_q, doc)
            if sim == 0.0 and search_q.lower() not in doc.lower():
                continue
            relevance = round(sim * 100.0, 1)
        else:
            relevance = 95.0 if r["role"] == profile.get("target_role") else 75.0
        filtered.append((relevance, r))

    filtered.sort(key=lambda item: (-item[0], -int(bool(item[1].get("bookmarked")))))

    col_list, col_add = st.columns([1.6, 1.0])
    with col_list:
        st.subheader(f"Saved Resources ({len(filtered)})")
        if not resources:
            st.info("Your Resource Vault is empty. Add your study links, docs, or notes using the form on the right.")
        elif not filtered:
            st.info("No saved resources matched your filter criteria.")

        today = datetime.now().strftime("%Y-%m-%d")
        for score, res in filtered:
            with st.container(border=True):
                h1, h2 = st.columns([3.2, 1.0])
                h1.markdown(f"**{res['title']}**")
                h2.caption(f"Fit: {score:.0f}% | {res['format']} ({res['duration_min']}m)")
                st.write(res["summary"])
                st.caption(f"Skill: `{res['skill']}` | Role: `{res['role']}` | URL: {res['url']}")

                b1, b2, b3 = st.columns(3)
                bm_label = "Remove Bookmark" if res.get("bookmarked") else "Bookmark"
                if b1.button(bm_label, key=f"bm_{res['id']}", width="stretch"):
                    res["bookmarked"] = not res.get("bookmarked", False)
                    log_activity("Resource Vault", f"Toggled bookmark: {res['title']}", "Bookmark")
                    st.rerun()
                if b2.button("Schedule in Planner", key=f"plan_res_{res['id']}", width="stretch"):
                    st.session_state["study_planner"].append(
                        {
                            "id": f"res-{res['id']}-{len(st.session_state['study_planner'])+1}",
                            "title": f"Study: {res['title'][:55]}",
                            "course": f"Resource Vault — {res['skill']}",
                            "priority": "Medium",
                            "duration_min": int(res["duration_min"]),
                            "time_block": "20:00 - 20:45",
                            "completed": False,
                            "date": today,
                        }
                    )
                    log_activity("Resource Vault", f"Scheduled '{res['title']}' in Study Planner", f"+{res['duration_min']}m")
                    st.toast("Added reading block to Daily Study Planner!")
                if b3.button("Delete", key=f"del_res_{res['id']}", width="stretch"):
                    resources.remove(res)
                    log_activity("Resource Vault", f"Removed resource: {res['title']}", "Deleted")
                    st.rerun()

    with col_add:
        with st.container(border=True):
            st.subheader("Add Custom Resource")
            with st.form("add_resource_form"):
                r_title = st.text_input("Title", placeholder="e.g., PyTest Best Practices Guide")
                r_cat = st.text_input("Category", placeholder="e.g., Engineering")
                r_skill = st.selectbox("Primary Skill", ALL_SKILLS)
                r_role = st.selectbox("Target Role", list(TARGET_ROLES.keys()))
                r_fmt = st.selectbox("Format", ["Docs", "Guide", "Tutorial", "Cheatsheet", "Video", "Paper"])
                r_dur = st.number_input("Est. Study Minutes", 5, 240, 30, step=5)
                r_url = st.text_input("URL / Location", placeholder="https://...")
                r_sum = st.text_area("Summary", placeholder="Key takeaways or description...", height=80)
                if st.form_submit_button("Save to Vault", type="primary", width="stretch"):
                    if r_title.strip():
                        resources.insert(
                            0,
                            {
                                "id": f"res-{len(resources)+1}-{datetime.now().strftime('%H%M%S')}",
                                "title": r_title.strip(),
                                "category": r_cat.strip() or "General",
                                "skill": r_skill,
                                "role": r_role,
                                "format": r_fmt,
                                "duration_min": int(r_dur),
                                "url": r_url.strip() or "Local Note",
                                "summary": r_sum.strip() or "User-saved study resource.",
                                "bookmarked": True,
                            },
                        )
                        log_activity("Resource Vault", f"Added resource: {r_title.strip()}", "+1 Resource")
                        st.toast("Resource saved to Vault!")
                        st.rerun()
