"""Glassmorphic Dark-Mode Authentication UI (Sign In & Create Account)."""

from __future__ import annotations

import streamlit as st

from core.database import authenticate_user, create_user
from core.state_manager import load_authenticated_user_state
from core.ui_theme import apply_auth_page_css


def render_auth_gate() -> None:
    """Render centered glassmorphic login/registration card and halt app until authenticated."""
    apply_auth_page_css()

    _, center_col, _ = st.columns([1.0, 1.55, 1.0])
    with center_col:
        with st.container(border=True):
            st.markdown(
                """
                <div class="auth-brand-wrap">
                    <div class="auth-brand-badge">Academic &amp; Career Intelligence</div>
                    <div class="auth-brand-title">Smart Campus Hub</div>
                    <p class="auth-brand-tagline">
                        Personal AI roadmaps, study telemetry, &amp; skill analytics — tailored solely to your data.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            tab_signin, tab_signup = st.tabs(["Sign In", "Create Account"])

            with tab_signin:
                with st.form("auth_signin_form"):
                    username = st.text_input(
                        "Username",
                        placeholder="Enter your username (e.g., jdoe_cs)",
                        key="signin_username",
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                        key="signin_password",
                    )
                    submit_signin = st.form_submit_button(
                        "Sign In to Campus Hub",
                        type="primary",
                        width="stretch",
                    )

                if submit_signin:
                    ok, result = authenticate_user(username, password)
                    if ok and isinstance(result, dict):
                        load_authenticated_user_state(
                            username=result["username"],
                            full_name=result["full_name"],
                            is_first_login=result["is_first_login"],
                        )
                        st.toast(f"Signed in as {result['full_name']}")
                        st.rerun()
                    else:
                        st.error(str(result))

            with tab_signup:
                with st.form("auth_signup_form"):
                    reg_name = st.text_input(
                        "Full Name",
                        placeholder="e.g., Jordan Taylor",
                        key="signup_fullname",
                    )
                    reg_user = st.text_input(
                        "Username",
                        placeholder="Choose a unique username (min 3 chars)",
                        key="signup_username",
                    )
                    reg_pass = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Create a strong password (min 6 chars)",
                        key="signup_password",
                    )
                    reg_confirm = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter your password",
                        key="signup_confirm",
                    )
                    submit_signup = st.form_submit_button(
                        "Create Account",
                        type="primary",
                        width="stretch",
                    )

                if submit_signup:
                    if reg_pass != reg_confirm:
                        st.error("Passwords do not match.")
                    else:
                        ok_create, msg = create_user(reg_name, reg_user, reg_pass)
                        if not ok_create:
                            st.error(msg)
                        else:
                            ok_auth, auth_res = authenticate_user(reg_user, reg_pass)
                            if ok_auth and isinstance(auth_res, dict):
                                load_authenticated_user_state(
                                    username=auth_res["username"],
                                    full_name=auth_res["full_name"],
                                    is_first_login=auth_res["is_first_login"],
                                )
                                st.toast(f"Welcome, {auth_res['full_name']}! Account created.")
                                st.rerun()
                            else:
                                st.success("Account created! Switch to Sign In to log in.")
