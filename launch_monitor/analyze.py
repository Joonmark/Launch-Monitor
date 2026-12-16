"""Turn a ball track into launch metrics."""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .flight import DEFAULT_SPIN, M_TO_YD, MPH_TO_MS, simulate
from .tracker import BALL_DIAMETER_M, Ball, track

MS_TO_MPH = 1 / MPH_TO_MS


@dataclass
class Shot:
    ball_speed_mph: float
    launch_angle_deg: float
    carry_yd: float
    apex_ft: float
    spin_rpm_assumed: float
    points_used: int
    fit_rms_px: float


def metrics_from_track(tr, fps: float, club: str = "driver", spin_rpm: float | None = None,
                       tilt_deg: float = 0.0) -> Shot:
    pts = np.array([(f, x, y) for f, x, y in tr.points], dtype=float)
    t = (pts[:, 0] - pts[0, 0]) / fps
    px_per_m = 2 * tr.address.r / BALL_DIAMETER_M

    # Linear fit over the first frames; gravity is negligible over ~30 ms.
    (vx, x0), (vy, y0) = np.polyfit(t, pts[:, 1], 1), np.polyfit(t, pts[:, 2], 1)
    resid = np.hypot(pts[:, 1] - (vx * t + x0), pts[:, 2] - (vy * t + y0))
    speed = np.hypot(vx, vy) / px_per_m
    launch = np.degrees(np.arctan2(-vy, abs(vx))) + tilt_deg  # image y points down

    spin = spin_rpm if spin_rpm is not None else DEFAULT_SPIN.get(club.lower(), 2700)
    fl = simulate(speed, launch, spin)
    return Shot(
        ball_speed_mph=round(speed * MS_TO_MPH, 1),
        launch_angle_deg=round(float(launch), 1),
        carry_yd=round(fl["carry_m"] * M_TO_YD, 1),
        apex_ft=round(fl["apex_m"] * 3.28084, 1),
        spin_rpm_assumed=spin,
        points_used=len(pts),
        fit_rms_px=round(float(np.sqrt(np.mean(resid**2))), 2),
    )


def analyze(video: str, fps: float = 240, club: str = "driver", spin_rpm: float | None = None,
            ball: Ball | None = None, thresh: int = 200, scale: float = 1.0,
            tilt_deg: float = 0.0, max_points: int = 8):
    tr = track(video, thresh=thresh, ball=ball, scale=scale, max_points=max_points)
    return metrics_from_track(tr, fps, club, spin_rpm, tilt_deg), tr


def shot_dict(shot: Shot) -> dict:
    return asdict(shot)
