import cv2
import numpy as np
import pytest

from launch_monitor import analyze, carry_yards
from launch_monitor.flight import MPH_TO_MS
from launch_monitor.tracker import BALL_DIAMETER_M

FPS = 240
R = 10
# cv2.circle(r=10, AA) covers ~pi*10.59^2 px, so use the drawn area as ground truth.
_disc = np.zeros((40, 40), np.uint8)
cv2.circle(_disc, (20, 20), R, 255, -1, cv2.LINE_AA)
PX_PER_M = 2 * np.sqrt(_disc.sum() / 255 / np.pi) / BALL_DIAMETER_M


def make_clip(path, speed_mph, launch_deg, direction=1, w=1280, h=720, seed=0):
    rng = np.random.default_rng(seed)
    x0, y0 = (300 if direction > 0 else w - 300), 560
    v = speed_mph * MPH_TO_MS * PX_PER_M / FPS  # px/frame
    a = np.radians(launch_deg)
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (w, h))
    impact = 40
    for i in range(70):
        fr = np.full((h, w, 3), (40, 90, 40), np.uint8)
        fr = cv2.add(fr, rng.integers(0, 12, fr.shape, dtype=np.uint8))
        cv2.rectangle(fr, (0, y0 + R), (w, h), (30, 70, 30), -1)  # ground
        # Club head sweeping through (grey, below the brightness threshold).
        cx = int(x0 - direction * (impact - i) * 25)
        cv2.rectangle(fr, (cx - 30, y0 - 15), (cx + 30, y0 + R), (120, 120, 120), -1)
        if i < impact:
            bx, by = x0, y0
        else:
            t = i - impact + 0.5
            bx = x0 + direction * v * np.cos(a) * t
            by = y0 - v * np.sin(a) * t
        cv2.circle(fr, (int(round(bx)), int(round(by))), R, (245, 245, 245), -1, cv2.LINE_AA)
        vw.write(fr)
    vw.release()


@pytest.mark.parametrize("speed,launch,direction", [
    (160, 11, 1), (120, 17, 1), (95, 25, -1), (60, 35, 1),
])
def test_speed_and_launch(tmp_path, speed, launch, direction):
    p = tmp_path / "clip.mp4"
    make_clip(p, speed, launch, direction)
    shot, tr = analyze(str(p), fps=FPS, club="7i")
    assert tr.impact_frame == 40
    assert shot.ball_speed_mph == pytest.approx(speed, rel=0.04)
    assert shot.launch_angle_deg == pytest.approx(launch, abs=1.0)


@pytest.mark.parametrize("speed,launch,spin,expected", [
    (167, 10.9, 2686, 275), (158, 9.2, 3655, 243), (120, 16.3, 7097, 172), (102, 24.2, 9304, 136),
])
def test_carry_vs_tour_averages(speed, launch, spin, expected):
    assert carry_yards(speed, launch, spin) == pytest.approx(expected, abs=8)


def test_no_ball(tmp_path):
    p = tmp_path / "empty.mp4"
    vw = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (320, 240))
    for _ in range(5):
        vw.write(np.zeros((240, 320, 3), np.uint8))
    vw.release()
    with pytest.raises(RuntimeError, match="No ball"):
        analyze(str(p))
