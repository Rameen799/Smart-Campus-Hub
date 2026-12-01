"""Module 11: Collaborative Study Lounge."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from core.ai_engine import analyze_skill_gaps
from core.knowledge_base import PEER_PROFILES, STUDY_LOUNGE_ROOMS, TARGET_ROLES
from core.state_manager import log_activity, save_current_user_state


def render() -> None:
    """Render Collaborative Study Lounge with virtual rooms, peer matching, chat, and shared notes."""
    st.header("11. Collaborative Study Lounge")
    st.caption(
        "Join campus study rooms, discover complementary peers based on your saved skill profile, "
        "post discussion messages, and save shared notes into your Resource Vault."
    )

    lounge = st.session_state["study_lounge"]
    profile = st.session_state["student_profile"]
    target_role = profile.get("target_role") or next(iter(TARGET_ROLES.keys()))
    gap_info = analyze_skill_gaps(profile.get("skills", {}), target_role)
    gap_set = set(gap_info["critical_gaps"] + gap_info["moderate_gaps"])

    room_map = {r["room_id"]: r for r in STUDY_LOUNGE_ROOMS}
    active_room_id = lounge.get("active_room_id", "")

    tab_rooms, tab_peers, tab_notes = st.tabs(
        ["Study Rooms & Live Chat", "AI Peer Matcher", "Shared Notes Board"]
    )

    with tab_rooms:
        col_rooms, col_chat = st.columns([1.0, 1.4])
        with col_rooms:
            st.subheader("Campus Study Pods")
            for rm in STUDY_LOUNGE_ROOMS:
                is_joined = rm["room_id"] in lounge["joined_rooms"]
                is_active = rm["room_id"] == active_room_id
                with st.container(border=True):
                    st.markdown(f"**{rm['name']}** {'(Active)' if is_active else ''}")
                    st.caption(f"{rm['topic']} | {rm['mode']}")
                    st.write(f"Goal: {rm['focus_goal']}")
                    b1, b2 = st.columns(2)
                    if b1.button("Enter Room", key=f"enter_{rm['room_id']}", disabled=is_active, width="stretch"):
                        lounge["active_room_id"] = rm["room_id"]
                        if rm["room_id"] not in lounge["joined_rooms"]:
                            lounge["joined_rooms"].append(rm["room_id"])
                        log_activity("Study Lounge", f"Entered {rm['name']}", "Joined")
                        st.rerun()
                    join_txt = "Leave" if is_joined else "Join"
                    if b2.button(join_txt, key=f"toggle_{rm['room_id']}", width="stretch"):
                        if is_joined:
                            lounge["joined_rooms"].remove(rm["room_id"])
                            if lounge["active_room_id"] == rm["room_id"]:
                                lounge["active_room_id"] = ""
                        else:
                            lounge["joined_rooms"].append(rm["room_id"])
                        save_current_user_state()
                        st.rerun()

        with col_chat:
            if active_room_id not in room_map:
                with st.container(border=True):
                    st.subheader("Room Feed")
                    st.info("No study pod selected. Click **Enter Room** on any pod on the left to start.")
            else:
                active_room = room_map[active_room_id]
                with st.container(border=True):
                    st.subheader(f"Room Feed: {active_room['name']}")
                    st.caption(f"Focus Goal: {active_room['focus_goal']}")
                    room_msgs = [m for m in lounge["messages"] if m["room_id"] == active_room_id]
                    if not room_msgs:
                        st.info("No messages in this room yet. Say hello to start a study sprint!")
                    for m in room_msgs[-12:]:
                        role = "user" if m["author"] == profile.get("name") else "assistant"
                        with st.chat_message(role):
                            st.markdown(f"**{m['author']}** ({m['time']}): {m['text']}")

                    new_msg = st.chat_input(f"Message {active_room['name']}...")
                    if new_msg:
                        lounge["messages"].append(
                            {
                                "room_id": active_room_id,
                                "author": profile.get("name") or "Student",
                                "time": datetime.now().strftime("%H:%M"),
                                "text": new_msg,
                            }
                        )
                        log_activity("Study Lounge", f"Posted in {active_room['name']}", "Message")
                        st.rerun()

    with tab_peers:
        st.subheader("Complementary Peer Recommendations")
        if not profile.get("target_role"):
            st.info("Set your Target Career Role and Skills in Module 1 for personalized peer synergy matching.")
        ranked_peers = []
        for peer in PEER_PROFILES:
            helps_with = sorted(set(peer["skills"]) & gap_set)
            same_role_bonus = 15 if peer["target_role"] == profile.get("target_role") else 0
            match_score = min(98, 50 + len(helps_with) * 14 + same_role_bonus)
            ranked_peers.append((match_score, helps_with, peer))
        ranked_peers.sort(key=lambda x: -x[0])

        cols = st.columns(2)
        for idx, (score, helps_with, peer) in enumerate(ranked_peers):
            with cols[idx % 2]:
                with st.container(border=True):
                    p1, p2 = st.columns([2.5, 1])
                    p1.markdown(f"### {peer['name']}")
                    p2.metric("Synergy", f"{score}%")
                    st.write(f"**{peer['major']}** | Target: {peer['target_role']}")
                    st.write(f"**Skills:** {', '.join(peer['skills'])}")
                    st.write(
                        f"**Can mentor you on:** {', '.join(helps_with) if helps_with else 'Peer accountability & code reviews'}"
                    )
                    st.caption(f"Status: {peer['status']}")
                    if st.button("Send Study Invite", key=f"invite_{peer['name']}"):
                        room_target = active_room_id or STUDY_LOUNGE_ROOMS[0]["room_id"]
                        lounge["active_room_id"] = room_target
                        lounge["messages"].append(
                            {
                                "room_id": room_target,
                                "author": profile.get("name") or "Student",
                                "time": datetime.now().strftime("%H:%M"),
                                "text": f"Invited {peer['name']} to co-study {target_role} topics!",
                            }
                        )
                        log_activity("Study Lounge", f"Sent study invite to {peer['name']}", "Collaborate")
                        st.toast(f"Study invite sent to {peer['name']}!")

    with tab_notes:
        col_n_list, col_n_add = st.columns([1.4, 1.0])
        with col_n_list:
            st.subheader("Shared Study Notes")
            if not lounge["shared_notes"]:
                st.info("No notes shared yet. Publish your first study note using the form on the right.")
            for idx, note in enumerate(lounge["shared_notes"]):
                with st.container(border=True):
                    st.markdown(f"**{note['title']}** — *by {note['author']}*")
                    st.write(note["content"])
                    if st.button("Save Note to Resource Vault", key=f"vault_note_{idx}"):
                        st.session_state["resources"].insert(
                            0,
                            {
                                "id": f"res-note-{idx}-{len(st.session_state['resources'])+1}",
                                "title": f"Study Note: {note['title']}",
                                "category": "Study Notes",
                                "skill": "Technical Documentation",
                                "role": target_role,
                                "format": "Cheatsheet",
                                "duration_min": 10,
                                "url": "Study Lounge Note",
                                "summary": note["content"],
                                "bookmarked": True,
                            },
                        )
                        log_activity("Study Lounge", f"Saved note '{note['title']}' to Resource Vault", "+1 Resource")
                        st.toast("Note saved to Resource Vault!")

        with col_n_add:
            with st.container(border=True):
                st.subheader("Publish a Note")
                with st.form("add_lounge_note"):
                    n_title = st.text_input("Note Title", placeholder="e.g., Binary Search Edge Cases")
                    n_body = st.text_area("Key Takeaways / Snippet", placeholder="Write concise summary or code notes...", height=110)
                    if st.form_submit_button("Share with Lounge", type="primary", width="stretch"):
                        if n_title.strip() and n_body.strip():
                            lounge["shared_notes"].insert(
                                0,
                                {
                                    "room_id": active_room_id or "general",
                                    "author": profile.get("name") or "Student",
                                    "title": n_title.strip(),
                                    "content": n_body.strip(),
                                },
                            )
                            log_activity("Study Lounge", f"Published shared note: {n_title.strip()}", "+1 Note")
                            st.toast("Shared note published!")
                            st.rerun()
