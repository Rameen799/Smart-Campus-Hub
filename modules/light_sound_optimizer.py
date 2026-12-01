"""Module 6: Ambient Light and Sound Optimizer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ai_engine import recommend_environment_optimization
from core.state_manager import log_activity
from core.ui_theme import ELECTRIC_PURPLE, NEON_CYAN, style_plotly_dark


def render() -> None:
    """Optimize lighting color temperature, illuminance, and acoustic masking from live IoT telemetry."""
    st.header("6. Ambient Light and Sound Optimizer")
    st.caption(
        "Closed-loop environmental controller that consumes your sampled readings from Module 5 "
        "to tune circadian lighting (Kelvin/brightness) and adaptive soundscapes."
    )

    iot = st.session_state["iot_state"]
    raw_sensor = iot.get("current")
    has_sensor = isinstance(raw_sensor, dict)
    cur_sensor = raw_sensor if has_sensor else {"lux": 0.0, "noise_db": 0.0, "co2_ppm": 0.0, "temp_c": 22.0}
    opt = st.session_state["optimizer_state"]
    ai_config = st.session_state["ai_config"]

    modes = [
        "Deep Coding & Focus",
        "Exam & Problem Solving",
        "Creative Brainstorming",
        "Evening Reading & Wind-Down",
    ]
    mode_idx = modes.index(opt.get("study_mode", modes[0])) if opt.get("study_mode") in modes else 0

    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        study_mode = c1.selectbox("Cognitive Task Mode", modes, index=mode_idx)
        opt["study_mode"] = study_mode
        rec = recommend_environment_optimization(cur_sensor, study_mode, ai_config)
        if c2.button("Apply AI Optimal Preset", type="primary", width="stretch"):
            opt["configured"] = True
            opt["lighting_kelvin"] = rec["recommended_kelvin"]
            opt["lighting_brightness_pct"] = rec["recommended_brightness_pct"]
            opt["soundscape"] = rec["recommended_soundscape"]
            opt["sound_volume_pct"] = rec["recommended_volume_pct"]
            opt["applied_count"] = int(opt.get("applied_count", 0)) + 1
            log_activity(
                "Light & Sound Optimizer",
                f"Applied {study_mode} preset ({rec['recommended_kelvin']}K, {rec['recommended_soundscape']})",
                "Calibrated",
            )
            st.toast("Optimal lighting and soundscape preset applied!")
            st.rerun()

    if not has_sensor:
        st.info("No IoT telemetry sampled yet in Module 5. Recommendations below use task-mode baselines until you sample a zone.")
    else:
        st.info(f"**Advisor ({rec['backend_used']}):** {rec['ai_tip']}")

    cur_kelvin = int(opt.get("lighting_kelvin", 0) or 0)
    cur_bright = int(opt.get("lighting_brightness_pct", 0) or 0)
    cur_vol = int(opt.get("sound_volume_pct", 0) or 0)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Room Light (Sensor)", f"{cur_sensor['lux']:.0f} lux" if has_sensor else "Not Sampled")
    m2.metric("Active Color Temp", f"{cur_kelvin} K" if cur_kelvin else "Not Set", delta=f"Rec: {rec['recommended_kelvin']} K")
    m3.metric("Room Noise (Sensor)", f"{cur_sensor['noise_db']} dBA" if has_sensor else "Not Sampled")
    m4.metric("Active Masking Vol", f"{cur_vol}%" if opt.get("configured") else "Not Set", delta=f"Rec: {rec['recommended_volume_pct']}%")

    col_ctrl, col_viz = st.columns([1.05, 1.15])
    with col_ctrl:
        with st.container(border=True):
            st.subheader("Manual Fine-Tuning Controls")
            with st.form("optimizer_controls_form"):
                kelvin = st.slider("Lighting Color Temperature (Kelvin)", 2400, 6500, cur_kelvin or rec["recommended_kelvin"], step=100)
                brightness = st.slider("Desk Lamp Brightness (%)", 10, 100, cur_bright or rec["recommended_brightness_pct"])
                sound_options = [
                    "Brown Noise + Soft Rain",
                    "Binaural Alpha Focus (40Hz)",
                    "Lo-Fi Acoustic Instrumental",
                    "Warm Fireplace & Pink Noise",
                    "Library White Noise",
                    "Silence (No Masking)",
                ]
                cur_sound = opt.get("soundscape", "")
                s_idx = sound_options.index(cur_sound) if cur_sound in sound_options else 0
                soundscape = st.selectbox("Acoustic Soundscape", sound_options, index=s_idx)
                volume = st.slider("Soundscape Volume (%)", 0, 100, cur_vol if opt.get("configured") else rec["recommended_volume_pct"])
                auto_adapt = st.toggle("Auto-adapt when IoT CO2/Noise spikes", value=bool(opt.get("auto_adapt", False)))

                if st.form_submit_button("Save Environment Settings", type="primary"):
                    opt["configured"] = True
                    opt["lighting_kelvin"] = kelvin
                    opt["lighting_brightness_pct"] = brightness
                    opt["soundscape"] = soundscape
                    opt["sound_volume_pct"] = volume
                    opt["auto_adapt"] = auto_adapt
                    opt["applied_count"] = int(opt.get("applied_count", 0)) + 1
                    log_activity("Light & Sound Optimizer", f"Tuned to {kelvin}K / {soundscape} ({volume}%)", "Updated")
                    st.toast("Environment controls saved.")
                    st.rerun()

    with col_viz:
        with st.container(border=True):
            st.subheader("Current vs. AI Recommended Targets")
            compare_df = pd.DataFrame(
                [
                    {"Parameter": "Color Temp (K / 100)", "Current": cur_kelvin / 100.0, "Recommended": rec["recommended_kelvin"] / 100.0},
                    {"Parameter": "Brightness (%)", "Current": float(cur_bright), "Recommended": float(rec["recommended_brightness_pct"])},
                    {"Parameter": "Masking Volume (%)", "Current": float(cur_vol), "Recommended": float(rec["recommended_volume_pct"])},
                ]
            )
            fig = px.bar(
                compare_df,
                x="Parameter",
                y=["Current", "Recommended"],
                barmode="group",
                color_discrete_sequence=[ELECTRIC_PURPLE, NEON_CYAN],
                height=340,
            )
            fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
            style_plotly_dark(fig)
            st.plotly_chart(fig, width="stretch")

            if has_sensor:
                st.markdown("**Active Sensor Alerts:**")
                for alert in rec["alerts"]:
                    st.markdown(f"- {alert}")
