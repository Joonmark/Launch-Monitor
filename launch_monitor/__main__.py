"""CLI: python -m launch_monitor shot.mov --club 7i"""
from __future__ import annotations

import argparse
import json
import sys

import cv2

from .analyze import analyze, shot_dict
from .flight import DEFAULT_SPIN
from .tracker import Ball


def annotate(video: str, tr, out: str) -> None:
    cap = cv2.VideoCapture(video)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), 30, (w, h))
    start, end = max(0, tr.impact_frame - 30), tr.points[-1][0] + 30
    pts = {f: (int(x), int(y)) for f, x, y in tr.points}
    a = tr.address
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok or i > end:
            break
        if i >= start:
            cv2.circle(fr, (int(a.x), int(a.y)), int(a.r * 1.5), (0, 255, 255), 2)
            for f, p in pts.items():
                if f <= i:
                    cv2.circle(fr, p, max(3, int(a.r)), (0, 0, 255), 2)
            vw.write(fr)
        i += 1
    cap.release()
    vw.release()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="launch_monitor", description="iPhone slow-mo golf launch monitor")
    p.add_argument("video")
    p.add_argument("--fps", type=float, default=240, help="capture frame rate (default 240)")
    p.add_argument("--club", default="driver", choices=sorted(DEFAULT_SPIN))
    p.add_argument("--spin", type=float, help="override assumed backspin (rpm)")
    p.add_argument("--ball", help="manual ball at address: X,Y,R in pixels")
    p.add_argument("--thresh", type=int, default=200, help="brightness threshold 0-255 for the ball")
    p.add_argument("--scale", type=float, default=1.0, help="downscale factor for speed, e.g. 0.5")
    p.add_argument("--tilt", type=float, default=0.0, help="camera roll correction (deg)")
    p.add_argument("--annotate", metavar="OUT.mp4", help="write tracked video")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    ball = Ball(*map(float, a.ball.split(","))) if a.ball else None
    try:
        shot, tr = analyze(a.video, a.fps, a.club, a.spin, ball, a.thresh, a.scale, a.tilt)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.annotate:
        annotate(a.video, tr, a.annotate)

    d = shot_dict(shot)
    if a.json:
        print(json.dumps(d))
    else:
        print(f"Ball speed   {shot.ball_speed_mph:6.1f} mph")
        print(f"Launch angle {shot.launch_angle_deg:6.1f} deg")
        print(f"Carry        {shot.carry_yd:6.1f} yd  (apex {shot.apex_ft} ft, "
              f"assumed spin {shot.spin_rpm_assumed:.0f} rpm)")
        print(f"[{shot.points_used} points, fit RMS {shot.fit_rms_px} px]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
