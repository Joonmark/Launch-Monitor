"""Upload page for iPhone: `streamlit run app.py`, then open http://<computer-ip>:8501 on the phone."""
import tempfile

import streamlit as st

from launch_monitor import analyze
from launch_monitor.flight import DEFAULT_SPIN

st.set_page_config(page_title="Launch Monitor", page_icon="⛳")
st.title("⛳ iPhone Launch Monitor")

club = st.selectbox("Club", list(DEFAULT_SPIN), index=0)
fps = st.select_slider("Capture fps", [120, 240], value=240)
video = st.file_uploader("Slow-mo video of the shot", type=["mov", "mp4", "m4v"])

if video:
    with tempfile.NamedTemporaryFile(suffix="." + video.name.rsplit(".", 1)[-1]) as f:
        f.write(video.read())
        f.flush()
        try:
            with st.spinner("Tracking ball..."):
                shot, _ = analyze(f.name, fps=fps, club=club, scale=0.5)
        except RuntimeError as e:
            st.error(str(e))
            st.stop()
    a, b, c = st.columns(3)
    a.metric("Ball speed", f"{shot.ball_speed_mph} mph")
    b.metric("Launch", f"{shot.launch_angle_deg}°")
    c.metric("Carry", f"{shot.carry_yd} yd")
    st.caption(f"Apex {shot.apex_ft} ft · assumed spin {shot.spin_rpm_assumed:.0f} rpm · "
               f"{shot.points_used} tracked points (fit RMS {shot.fit_rms_px} px)")
    history = st.session_state.setdefault("shots", [])
    history.append({"club": club, **shot.__dict__})
    st.dataframe(history[::-1])
