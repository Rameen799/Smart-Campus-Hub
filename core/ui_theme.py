"""Dark-mode SaaS UI styling and Plotly chart theme helpers for Smart Campus Hub."""

from __future__ import annotations

from typing import Any

import streamlit as st

NEON_CYAN = "#00F5D4"
ELECTRIC_PURPLE = "#8B5CF6"
DEEP_BG = "#0E1117"
CARD_BG = "#161B22"
MUTED_TEXT = "#94A3B8"
CHART_SEQUENCE = ["#00F5D4", "#8B5CF6", "#38BDF8", "#C084FC", "#2DD4BF", "#A78BFA"]

_DARK_SAAS_CSS = """
<style>
/* Global App & Canvas */
html, body, .stApp, [data-testid="stAppViewContainer"] {
    background-color: #0E1117 !important;
    color: #F0F6FC !important;
}

[data-testid="stHeader"] {
    background-color: rgba(14, 17, 23, 0.85) !important;
    backdrop-filter: blur(10px);
    border-bottom: 1px solid rgba(139, 92, 246, 0.18);
}

.main .block-container {
    padding-top: 1.75rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1400px;
}

/* Sidebar Surface */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B0F17 0%, #111622 100%) !important;
    border-right: 1px solid rgba(139, 92, 246, 0.25) !important;
}

[data-testid="stSidebar"] [data-testid="stExpander"] {
    background-color: #161B22 !important;
    border: 1px solid rgba(139, 92, 246, 0.26) !important;
    border-radius: 12px !important;
    margin-bottom: 0.45rem !important;
}

/* Modern Dark Cards (st.container(border=True)) */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(155deg, #161B22 0%, #121720 100%) !important;
    border: 1px solid rgba(139, 92, 246, 0.3) !important;
    border-radius: 14px !important;
    padding: 1.15rem 1.25rem !important;
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35), 0 0 18px rgba(139, 92, 246, 0.07);
    transition: border-color 0.22s ease, box-shadow 0.22s ease;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(0, 245, 212, 0.45) !important;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.45), 0 0 22px rgba(0, 245, 212, 0.12);
}

/* Metric Cards */
[data-testid="stMetric"] {
    background: linear-gradient(155deg, #161B22 0%, #131924 100%) !important;
    border: 1px solid rgba(139, 92, 246, 0.3) !important;
    border-radius: 12px !important;
    padding: 0.9rem 1.1rem !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3), 0 0 14px rgba(0, 245, 212, 0.05);
}

[data-testid="stMetricLabel"] {
    color: #94A3B8 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em;
}

[data-testid="stMetricValue"] {
    color: #00F5D4 !important;
    font-weight: 700 !important;
}

[data-testid="stMetricDelta"] {
    color: #C4B5FD !important;
}

/* Buttons */
button[kind="primary"] {
    background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(0, 245, 212, 0.45) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 0 14px rgba(139, 92, 246, 0.35) !important;
    transition: all 0.2s ease !important;
}

button[kind="primary"]:hover {
    background: linear-gradient(135deg, #00F5D4 0%, #8B5CF6 100%) !important;
    color: #0E1117 !important;
    border-color: #00F5D4 !important;
    box-shadow: 0 0 20px rgba(0, 245, 212, 0.45) !important;
}

button[kind="secondary"] {
    background-color: #161B22 !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(139, 92, 246, 0.3) !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
}

button[kind="secondary"]:hover {
    border-color: #00F5D4 !important;
    color: #00F5D4 !important;
    background-color: rgba(0, 245, 212, 0.07) !important;
    box-shadow: 0 0 12px rgba(0, 245, 212, 0.16) !important;
}

/* Tabs */
[data-baseweb="tab-list"] {
    gap: 0.5rem;
    background-color: #161B22 !important;
    padding: 0.35rem !important;
    border-radius: 12px !important;
    border: 1px solid rgba(139, 92, 246, 0.25);
}

[data-baseweb="tab"] {
    border-radius: 8px !important;
    color: #94A3B8 !important;
    font-weight: 600 !important;
    padding: 0.45rem 1rem !important;
}

[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, rgba(0, 245, 212, 0.16), rgba(139, 92, 246, 0.22)) !important;
    color: #00F5D4 !important;
    border: 1px solid rgba(0, 245, 212, 0.4) !important;
}

/* Expanders & Forms */
[data-testid="stExpander"] {
    background-color: #161B22 !important;
    border: 1px solid rgba(139, 92, 246, 0.28) !important;
    border-radius: 12px !important;
}

[data-testid="stForm"] {
    background-color: transparent !important;
    border: none !important;
    padding: 0 !important;
}

/* Progress Bars */
[data-testid="stProgress"] > div > div > div > div {
    background: linear-gradient(90deg, #8B5CF6 0%, #00F5D4 100%) !important;
}

/* Inputs & Selectboxes */
[data-baseweb="input"] > div,
[data-baseweb="select"] > div,
[data-baseweb="textarea"] > div {
    background-color: #0E1117 !important;
    border: 1px solid rgba(139, 92, 246, 0.32) !important;
    border-radius: 10px !important;
    color: #F0F6FC !important;
}

[data-baseweb="input"] > div:focus-within,
[data-baseweb="select"] > div:focus-within,
[data-baseweb="textarea"] > div:focus-within {
    border-color: #00F5D4 !important;
    box-shadow: 0 0 10px rgba(0, 245, 212, 0.2) !important;
}

/* Chat Messages & Alerts */
[data-testid="stChatMessage"] {
    background-color: #161B22 !important;
    border: 1px solid rgba(139, 92, 246, 0.25) !important;
    border-radius: 12px !important;
    padding: 0.85rem 1rem !important;
}

[data-testid="stAlert"] {
    background-color: #161B22 !important;
    border: 1px solid rgba(0, 245, 212, 0.32) !important;
    border-radius: 12px !important;
}

/* DataFrames */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(139, 92, 246, 0.25) !important;
    border-radius: 12px !important;
    overflow: hidden;
}

/* Headings & Dividers */
h1, h2, h3 {
    color: #F0F6FC !important;
    letter-spacing: -0.015em;
}

hr {
    border-color: rgba(139, 92, 246, 0.22) !important;
}
</style>
"""


def apply_dark_saas_theme() -> None:
    """Inject the custom dark-mode SaaS CSS with Cyan and Electric Purple accents."""
    st.markdown(_DARK_SAAS_CSS, unsafe_allow_html=True)


_AUTH_PAGE_CSS = """
<style>
/* Completely hide sidebar and collapse control on the login screen */
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"],
section[data-testid="stSidebar"] {
    display: none !important;
    width: 0 !important;
}

.stApp, [data-testid="stAppViewContainer"] {
    background: radial-gradient(circle at 20% 20%, rgba(139, 92, 246, 0.16), transparent 45%),
                radial-gradient(circle at 80% 15%, rgba(0, 245, 212, 0.12), transparent 40%),
                #0E1117 !important;
}

.main .block-container {
    padding-top: 3.5rem !important;
    max-width: 960px !important;
}

/* Glassmorphic Auth Card Enhancement */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(22, 27, 34, 0.72) !important;
    backdrop-filter: blur(18px) !important;
    -webkit-backdrop-filter: blur(18px) !important;
    border: 1px solid rgba(139, 92, 246, 0.36) !important;
    border-radius: 18px !important;
    padding: 1.75rem 1.85rem !important;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55), 0 0 32px rgba(0, 245, 212, 0.08) !important;
}

.auth-brand-wrap {
    text-align: center;
    padding-bottom: 0.75rem;
}

.auth-brand-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #00F5D4;
    background: rgba(0, 245, 212, 0.1);
    border: 1px solid rgba(0, 245, 212, 0.35);
    margin-bottom: 0.6rem;
}

.auth-brand-title {
    font-size: 1.85rem;
    font-weight: 800;
    background: linear-gradient(90deg, #00F5D4 0%, #8B5CF6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0.1rem 0 0.3rem 0;
}

.auth-brand-tagline {
    color: #94A3B8;
    font-size: 0.92rem;
    margin: 0;
}
</style>
"""


def apply_auth_page_css() -> None:
    """Hide the sidebar and style the centered glassmorphic authentication card."""
    st.markdown(_AUTH_PAGE_CSS, unsafe_allow_html=True)


def style_plotly_dark(fig: Any) -> Any:
    """Apply cohesive dark slate card styling and neon accent colors to a Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(14,17,23,0.55)",
        font=dict(color="#E2E8F0"),
        colorway=CHART_SEQUENCE,
    )
    fig.update_xaxes(gridcolor="rgba(139, 92, 246, 0.15)", zerolinecolor="rgba(139, 92, 246, 0.25)")
    fig.update_yaxes(gridcolor="rgba(139, 92, 246, 0.15)", zerolinecolor="rgba(139, 92, 246, 0.25)")
    return fig
