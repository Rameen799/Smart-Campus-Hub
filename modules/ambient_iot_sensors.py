"""Module 5: Simulated Ambient IoT Sensors for study environment monitoring."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.knowledge_base import CAMPUS_SPACES
from core.state_manager import (
    compute_comfort_score,
    log_activity,
    sample_initial_zone_reading,
    save_current_user_state,
)
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def _append_sensor_tick(space_name: str, scenario: str = "Normal Drift") -> None:
    iot = st.session_state["iot_state"]
    cur = iot.get("current") or sample_initial_zone_reading(space_name)
    rng = np.random.default_rng()

    temp = float(cur["temp_c"]) + float(rng.normal(0, 0.25))
    hum = float(cur["humidity_pct"]) + float(rng.normal(0, 1.0))
    co2 = float(cur["co2_ppm"]) + float(rng.normal(0, 28))
    lux = float(cur["lux"]) + float(rng.normal(0, 15))
    noise = float(cur["noise_db"]) + float(rng.normal(0, 2.0))
    occ = float(cur["occupancy_pct"]) + float(rng.normal(0, 4.0))

    if scenario == "Peak Crowd Spike":
        co2 += 240
        noise += 12
        occ = min(98.0, occ + 25)
        temp += 0.9
    elif scenario == "Fresh Air & Quiet Reset":
        co2 = max(440.0, co2 - 320)
        noise = max(30.0, noise - 11)
        occ = max(15.0, occ - 20)
        temp = 21.8

    temp = round(float(np.clip(temp, 17.0, 30.0)), 1)
    hum = round(float(np.clip(hum, 25.0, 75.0)), 1)
    co2 = round(float(np.clip(co2, 420.0, 1800.0)), 0)
    lux = round(float(np.clip(lux, 100.0, 800.0)), 0)
    noise = round(float(np.clip(noise, 26.0, 80.0)), 1)
    occ = round(float(np.clip(occ, 5.0, 100.0)), 0)
    comfort = compute_comfort_score(temp, hum, co2, lux, noise)

    tick = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "space": space_name,
        "temp_c": temp,
        "humidity_pct": hum,
        "co2_ppm": co2,
        "lux": lux,
        "noise_db": noise,
        "occupancy_pct": occ,
        "comfort_score": comfort,
    }
    iot["selected_space"] = space_name
    iot["current"] = tick
    iot["history"].append(tick)
    iot["history"] = iot["history"][-24:]
    iot["tick_count"] = int(iot.get("tick_count", 0)) + 1


def render() -> None:
    """Render live simulated IoT study environment telemetry when initiated by the user."""
    st.header("5. Simulated Ambient IoT Sensors")
    st.caption(
        "Real-time simulated MQTT-style telemetry across campus study spaces for thermal, "
        "air quality (CO2), illuminance, acoustic dBA, and occupancy monitoring."
    )

    iot = st.session_state["iot_state"]
    spaces = list(CAMPUS_SPACES.keys())
    cur_space = iot.get("selected_space", "")
    space_idx = spaces.index(cur_space) if cur_space in spaces else 0

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.8, 1.3, 1.0, 1.0])
        selected_space = c1.selectbox("Campus Study Zone", spaces, index=space_idx)
        scenario = c2.selectbox("Simulation Event", ["Normal Drift", "Peak Crowd Spike", "Fresh Air & Quiet Reset"])
        if c3.button("Sample Telemetry", type="primary", width="stretch"):
            if selected_space != cur_space or iot.get("current") is None:
                baseline = sample_initial_zone_reading(selected_space)
                iot["selected_space"] = selected_space
                iot["current"] = baseline
                iot["history"] = [baseline]
            if scenario != "Normal Drift" or len(iot.get("history", [])) >= 1:
                _append_sensor_tick(selected_space, scenario)
            log_activity("IoT Sensors", f"Sampled {selected_space} ({scenario})", f"{iot['current']['comfort_score']}/100")
            st.rerun()
        if c4.button("Clear Telemetry", width="stretch"):
            iot["selected_space"] = ""
            iot["current"] = None
            iot["history"] = []
            iot["tick_count"] = 0
            save_current_user_state()
            st.toast("IoT telemetry cleared.")
            st.rerun()

    cur = iot.get("current")
    if not isinstance(cur, dict):
        m1, m2, m3, m4, m5, m6 = st.columns(6)
        m1.metric("Temp", "—")
        m2.metric("Humidity", "—")
        m3.metric("CO2 Level", "—")
        m4.metric("Illuminance", "—")
        m5.metric("Noise", "—")
        m6.metric("Comfort Score", "0/100")
        st.info("No sensor telemetry sampled yet. Select a Campus Study Zone above and click **Sample Telemetry**.")
        return

    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Temp", f"{cur['temp_c']} °C", delta=f"{cur['temp_c'] - 22.0:+.1f} vs 22°C")
    m2.metric("Humidity", f"{cur['humidity_pct']}%")
    m3.metric("CO2 Level", f"{cur['co2_ppm']:.0f} ppm", delta="High" if cur["co2_ppm"] > 1000 else "Normal")
    m4.metric("Illuminance", f"{cur['lux']:.0f} lux")
    m5.metric("Noise", f"{cur['noise_db']} dBA", delta="Loud" if cur["noise_db"] > 52 else "Quiet")
    m6.metric("Comfort Score", f"{cur['comfort_score']}/100")

    if cur["co2_ppm"] >= 1000 or cur["noise_db"] >= 55:
        st.warning(
            f"Environmental Alert in **{cur['space']}**: "
            f"CO2={cur['co2_ppm']:.0f} ppm, Noise={cur['noise_db']} dBA. "
            "Open the **Ambient Light & Sound Optimizer** (Module 6) to adapt lighting and acoustic masking."
        )
    else:
        st.success(f"**{cur['space']}** is operating inside healthy cognitive ergonomics thresholds.")

    df_hist = pd.DataFrame(iot["history"])
    col_left, col_right = st.columns(2)
    with col_left:
        with st.container(border=True):
            st.subheader("Air Quality (CO2 ppm) Trend")
            fig_co2 = px.line(
                df_hist,
                x="time",
                y=["co2_ppm"],
                markers=True,
                color_discrete_sequence=[NEON_CYAN],
                height=320,
            )
            fig_co2.add_hline(y=1000, line_dash="dash", line_color="#F43F5E", annotation_text="1000 ppm Alert")
            fig_co2.update_layout(margin=dict(l=10, r=10, t=20, b=10), showlegend=False, yaxis_title="CO2 (ppm)")
            style_plotly_dark(fig_co2)
            st.plotly_chart(fig_co2, width="stretch")

    with col_right:
        with st.container(border=True):
            st.subheader("Comfort Score & Ambient Noise (dBA)")
            fig_c = px.line(
                df_hist,
                x="time",
                y=["comfort_score", "noise_db"],
                markers=True,
                color_discrete_sequence=[NEON_CYAN, ELECTRIC_PURPLE],
                height=320,
            )
            fig_c.update_layout(margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
            style_plotly_dark(fig_c)
            st.plotly_chart(fig_c, width="stretch")
