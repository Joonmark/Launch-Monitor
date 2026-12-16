# iPhone Golf Launch Monitor

Turns an iPhone 240 fps slow-mo video into **ball speed**, **launch angle** and **estimated carry**.

## How it works
1. Finds the ball at address. Its known diameter (42.67 mm) sets the pixels-per-metre scale.
2. Detects impact: the frame where the ball's address spot stops being bright.
3. Tracks the ball for the next ~8 frames. A line fit gives velocity, then speed and launch angle.
4. Simulates the flight (drag + lift, RK4) with typical tour spin for the club. A single camera can't measure spin. Calibrated against TrackMan tour averages (within ~6 yd).

## Recording setup (matters most)
- **Side-on view**: tripod about 2–3 m away, perpendicular to the target line, ball in the lower-middle of the frame. Leave ~2 m of flight path visible in front of the ball.
- **Phone level** (use the camera grid/level). Correct a known roll with `--tilt`.
- **Slo-mo at 240 fps**, 1080p, **bright daylight**. A fast shutter means less blur. Use a white ball on a darker background.
- Keep the ball and the club's path in the same plane as the focus. Don't zoom.

## Use
```bash
pip install -r requirements.txt

# CLI
python -m launch_monitor shot.mov --club 7i --annotate tracked.mp4

# Phone upload page (computer and phone on the same Wi-Fi)
streamlit run app.py --server.address 0.0.0.0
# open http://<computer-ip>:8501 in Safari and pick the slow-mo from Photos
```

Options: `--fps` (default 240, the *capture* rate, even when iOS exports at 30 fps), `--spin` (override rpm), `--ball X,Y,R` (manual ball location), `--thresh` (ball brightness), `--scale 0.5` (faster on 4K).

## Accuracy limits
- Spin, side angle and club data aren't measured, so carry is an estimate.
- A ball flying toward or away from the camera breaks the scale assumption. Keep the view side-on.
- Driver speeds at 240 fps give only ~6–8 frames in view. A wider view gives more points.

## Tests
`pytest`: synthetic slow-mo clips with known speed and angle (±4% / ±1°), plus carry against tour averages.
