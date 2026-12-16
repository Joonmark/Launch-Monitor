"""Find the ball at address, detect impact, and track it through the first frames of flight."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

BALL_DIAMETER_M = 0.04267


@dataclass
class Ball:
    x: float
    y: float
    r: float  # radius in px


@dataclass
class Track:
    address: Ball
    impact_frame: int
    points: list[tuple[int, float, float]] = field(default_factory=list)  # (frame, x, y)


def _gray(frame: np.ndarray, scale: float) -> np.ndarray:
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    if scale != 1.0:
        g = cv2.resize(g, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(g, (5, 5), 0)


def _bright_blobs(mask: np.ndarray, min_area: float, max_area: float):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in contours:
        area = cv2.contourArea(c)
        if not (min_area <= area <= max_area):
            continue
        m = cv2.moments(c)
        if m["m00"] == 0:
            continue
        per = cv2.arcLength(c, True)
        circ = 4 * np.pi * area / (per * per) if per else 0
        out.append((m["m10"] / m["m00"], m["m01"] / m["m00"], area, circ))
    return out


def find_address_ball(gray: np.ndarray, thresh: int) -> Ball:
    """Most circular bright blob in the frame = ball at address."""
    _, mask = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)
    h, w = gray.shape
    blobs = [b for b in _bright_blobs(mask, 12, (min(h, w) * 0.1) ** 2) if b[3] > 0.7]
    if not blobs:
        raise RuntimeError("No ball found at address. Use brighter light or pass --ball X,Y,R.")
    x, y, area, _ = max(blobs, key=lambda b: (b[3], b[2]))
    return refine_radius(gray, Ball(x, y, float(np.sqrt(area / np.pi))))


def refine_radius(gray: np.ndarray, b: Ball) -> Ball:
    """Re-measure radius at half-max between ball and its surroundings (edge blur is symmetric)."""
    k = int(b.r * 3)
    y0, x0 = max(0, int(b.y) - k), max(0, int(b.x) - k)
    patch = gray[y0:int(b.y) + k + 1, x0:int(b.x) + k + 1]
    yy, xx = np.mgrid[:patch.shape[0], :patch.shape[1]]
    d = np.hypot(xx + x0 - b.x, yy + y0 - b.y)
    inner = patch[d < b.r * 0.5].mean()
    outer = np.median(patch[(d > b.r * 2) & (d < b.r * 3)])
    # Area-weighted fraction above background gives sub-pixel area.
    frac = np.clip((patch[d < b.r * 2].astype(float) - outer) / max(inner - outer, 1), 0, 1)
    return Ball(b.x, b.y, float(np.sqrt(frac.sum() / np.pi)))


def track(video_path: str, thresh: int = 200, ball: Ball | None = None,
          scale: float = 1.0, max_points: int = 12) -> Track:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open {video_path}")

    ok, frame = cap.read()
    if not ok:
        raise RuntimeError("Empty video")
    bg = _gray(frame, scale).astype(np.float32)
    if ball is None:
        ball = find_address_ball(bg.astype(np.uint8), thresh)
    else:
        ball = Ball(ball.x * scale, ball.y * scale, ball.r * scale)

    ball_area = np.pi * ball.r**2
    r_in = max(2, int(ball.r * 0.6))
    roi = lambda g: g[int(ball.y) - r_in:int(ball.y) + r_in + 1, int(ball.x) - r_in:int(ball.x) + r_in + 1]
    ball_level = float(roi(bg).mean())

    tr = Track(address=ball, impact_frame=-1)
    idx = 0
    direction = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        idx += 1
        g = _gray(frame, scale)

        if tr.impact_frame < 0:
            # Impact = the ball's address spot is no longer bright.
            if roi(g).mean() < ball_level - 0.5 * (ball_level - thresh * 0.5):
                tr.impact_frame = idx
            else:
                cv2.accumulateWeighted(g, bg, 0.05)  # keep background fresh pre-impact
                continue

        changed = cv2.absdiff(g, bg.astype(np.uint8)) > 40
        mask = ((g > thresh) & changed).astype(np.uint8) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        # Motion blur stretches the ball, so allow large areas.
        blobs = _bright_blobs(mask, ball_area * 0.3, ball_area * 12)
        blobs = [b for b in blobs if np.hypot(b[0] - ball.x, b[1] - ball.y) > ball.r * 1.5]
        if not blobs:
            if tr.points:
                break  # ball left the frame
            if idx - tr.impact_frame > 6:
                break
            continue

        if tr.points:
            _, px, py = tr.points[-1]
            if len(tr.points) >= 2:
                _, qx, qy = tr.points[-2]
                px, py = 2 * px - qx, 2 * py - qy  # constant-velocity prediction
            cand = min(blobs, key=lambda b: np.hypot(b[0] - px, b[1] - py))
            step = np.hypot(cand[0] - tr.points[-1][1], cand[1] - tr.points[-1][2])
            if direction and np.sign(cand[0] - tr.points[-1][1]) != direction:
                break
        else:
            cand = min(blobs, key=lambda b: np.hypot(b[0] - ball.x, b[1] - ball.y))
            step = 0
        if tr.points and step > ball.r * 60:
            break
        tr.points.append((idx, cand[0] / scale, cand[1] / scale))
        if len(tr.points) == 2:
            direction = int(np.sign(tr.points[1][1] - tr.points[0][1])) or 1
        if len(tr.points) >= max_points:
            break

    cap.release()
    tr.address = Ball(ball.x / scale, ball.y / scale, ball.r / scale)
    if tr.impact_frame < 0:
        raise RuntimeError("Impact not detected. Is the ball in view and well lit?")
    if len(tr.points) < 3:
        raise RuntimeError(f"Only {len(tr.points)} ball positions after impact; need >= 3. "
                           "Move the phone back for a wider view or use 240 fps.")
    return tr
